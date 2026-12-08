---
description: Use when building Moodle Routing Engine routes or the REST API v2 — #[route] attribute, classes/route/api, route\controller, route\shim, /api/rest/v2, r.php, routerconfigured, path_parameter/query_parameter/header_object, payload_response, OpenAPI/Swagger, #[scopeset], #[unscoped_resource], OAuth2 server, personal access tokens, route_testcase, \core\di injection.
tools: ['codebase', 'search', 'editFiles', 'runCommands']
---
# Moodle Routing Engine & REST API

## Overview

Since 4.5 Moodle ships a router built on Slim 4 + FastRoute, entered through `r.php`. Routes are methods carrying the `\core\router\route` attribute, discovered by namespace: the L2 namespace is `route`, the L3 namespace selects the **route group** (prefix + middleware). Method arguments are resolved by name from the request/response, path args, request attributes (mapped params) and the DI container. Every route in `route\api` is described in an auto-generated OpenAPI spec. Since 5.3 API routes are callable with OAuth2 access tokens and personal access tokens, gated by **scopes** plus normal capability checks.

## When to Use

- Exposing a plugin resource as a REST endpoint under `/api/rest/v2/<component>/...`
- Replacing a legacy `.php` page with a routed controller, keeping old URLs working via a shim
- Declaring scopes for OAuth2 / personal-access-token clients (5.3+)
- Testing routes, parameter validation, or scope declarations in PHPUnit

**Skip when:** the caller is the Moodle mobile app, `core/ajax`, or an existing `wstoken` integration — those use classic external functions (`db/services.php`), see `moodle-web-services`.

## Route groups and URLs

| L3 namespace | Group prefix | Middleware highlights | Since |
|---|---|---|---|
| `<component>\route\api` | `/api/rest/v2` | CORS, API validation, token/OAuth2 auth, error handling | 4.5 |
| `<component>\route\controller` | `/` | Moodle authentication, validation | 5.0 |
| `<component>\route\shim` | legacy path in component dir | validation | 5.0 |

Final path = group prefix + component segment + `#[route]` path. Component segment: plugins use frankenstyle (`local_example`); core subsystems drop `core_` (`core_course` -> `course`). Unknown L3 namespaces are ignored.

- `$CFG->routerconfigured = false` (default): URLs are `https://site/r.php/api/rest/v2/local_example/items`.
- Web server rewrites unknown paths to `r.php` + `$CFG->routerconfigured = true`: `r.php` can be dropped.
- OpenAPI spec: `/api/rest/v2/openapi.json`. Swagger UI: `/admin/swagger` (shimmed from `admin/swaggerui.php`; 5.3 sets Swagger `oauth2RedirectUrl` to `/admin/swagger/oauth2-redirect` for "Authorize" with PKCE).

Routes are cached in MUC (`core/routes`): **purge caches** after adding/changing a route or scope class.

## Defining an API route

`local/example/classes/route/api/items.php`:

```php
<?php
namespace local_example\route\api;

use core\param;
use core\router\route;
use core\router\scope\scopeset;
use core\router\schema\parameters\path_parameter;
use core\router\schema\parameters\query_parameter;
use core\router\schema\response\payload_response;
use Psr\Http\Message\ResponseInterface;
use Psr\Http\Message\ServerRequestInterface;

class items {
    // GET /api/rest/v2/local_example/items/{itemid}?full=1
    #[route(
        path: '/items/{itemid}',
        method: ['GET'],
        title: 'Fetch an item',
        description: 'Return a single item visible to the current user',
        pathtypes: [
            new path_parameter(name: 'itemid', type: param::INT),
        ],
        queryparams: [
            new query_parameter(
                name: 'full',
                type: param::BOOL,
                description: 'Include the full description',
                default: false,
            ),
        ],
        responses: [
            new \core\router\schema\response\response(
                statuscode: 200,
                description: 'OK',
                content: [
                    new \core\router\schema\response\content\json_media_type(
                        schema: new \core\router\schema\objects\schema_object(content: [
                            'id' => new \core\router\schema\objects\scalar_type(param::INT),
                            'name' => new \core\router\schema\objects\scalar_type(param::TEXT),
                        ]),
                    ),
                ],
            ),
        ],
    )]
    #[scopeset(new \local_example\route\scope\item\read())]
    public function get_item(
        ServerRequestInterface $request,
        ResponseInterface $response,
        int $itemid,
    ): payload_response {
        global $DB;

        $item = $DB->get_record('local_example_items', ['id' => $itemid], '*', MUST_EXIST);
        $full = $request->getQueryParams()['full']; // validated + defaulted by the router
        $context = \core\context\course::instance($item->courseid);
        require_capability('local/example:view', $context);

        return new payload_response(
            payload: [
                'id' => (int) $item->id,
                'name' => format_string($item->name, true, ['context' => $context]),
            ],
            request: $request,
            response: $response,
        );
    }
}
```

Rules:
- Methods default to `GET`. A class-level `#[route(path: ...)]` acts as a prefix/defaults for method routes; it cannot handle requests itself.
- Return a `payload_response` (serialised to JSON and validated against `responses`) or any PSR-7 `ResponseInterface`. Never hand-encode JSON.
- Other `#[route]` options: `headerparams`, `requestbody` (`\core\router\schema\request_body`, read via `$request->getParsedBody()`), `security`, `deprecated`, `tags`, `cookies` (`false` for stateless endpoints), `requirelogin` (`new \core\router\require_login(...)`).

## Parameters

| Kind | Class | Read it via |
|---|---|---|
| Path | `\core\router\schema\parameters\path_parameter` (in `pathtypes`) | method arg with the same name, or `array $args` |
| Query | `\core\router\schema\parameters\query_parameter` (in `queryparams`) | `$request->getQueryParams()` |
| Header | `\core\router\schema\parameters\header_object` (in `headerparams`) | `$request->getHeaderLine()` |

- `type:` is a `\core\param` enum case (`param::INT`, `param::ALPHANUM`, `param::SAFEPATH`...). Also `description`, `required`, `default`, `examples`. Query params are optional unless `required: true`.
- Optional path segments: `'/items[/{itemid}]'` — the method arg must then be nullable (`?int $itemid`). Everything after the first optional segment is optional.
- **Mapped parameters** load records for you. `new \core\router\parameters\path_course()` accepts `{course}` as id, `idnumber:X` or `name:shortname`, throws not-found, and injects `\stdClass $course` and `$coursecontext`. Also: `path_coursemodule`, `path_section`, `path_user`, `path_component`, `path_themename`, `query_course`, `query_coursemodule`, `query_returnurl`, `header_language`.

## Scopes (5.3+)

Every `#[route]` method in a `route\api` namespace **must** carry one or more `#[scopeset]` or exactly `#[unscoped_resource]`. A core PHPUnit test scans all `route\api` routes and fails otherwise. Scopes only apply to OAuth2 / personal-access-token requests; cookie-session requests skip them.

```php
use core\router\scope\scopeset;
use core\router\scope\unscoped_resource;
use local_example\route\scope\item;

#[scopeset(new item\read(), new item\write())]  // AND: both required
public function update_item(/* ... */) {}

#[scopeset(new item\read())]                    // repeated attribute = OR
#[scopeset(new item\read_any())]
public function list_items(ServerRequestInterface $request /* ... */) {
    if (\core\router\util::has_scope_granted($request, new item\read_any())) {
        // Broader behaviour; still check capabilities.
    }
}

#[unscoped_resource]                            // deliberate, reviewable "no scope"
public function status(/* ... */) {}
```

Define scopes in `classes/route/scope/` — no registration; discovered and cached:

```php
<?php
// local/example/classes/route/scope/item/abstract_scope.php
namespace local_example\route\scope\item;

#[\core\router\scope\identifier_attribute('item')]
abstract class abstract_scope extends \core\router\scope\abstract_scope {
}

// local/example/classes/route/scope/item/read.php  => "local_example:item:read"

#[\core\router\scope\identifier_attribute('read')]
#[\core\router\scope\summary_attribute('item_read_scope_summary', 'local_example')]
#[\core\router\scope\description_attribute('item_read_scope_desc', 'local_example')]
class read extends abstract_scope {
}
```

- Identifier segments: lowercase letter first, then `[a-z0-9_]`; no `:` and no component (prepended automatically).
- Every class in the hierarchy needs `identifier_attribute`; concrete leaf classes need `summary_attribute` (missing = `coding_exception`). Add the lang strings.
- Hierarchy is honoured: a token granted a concrete ancestor scope satisfies routes requiring its descendants.
- Unknown scope classes (e.g. from a newer Moodle) become `unknown_scope` and never match — fail-safe.
- Renaming/removing a scope breaks every client granted it. Add new scopes instead.

## Authentication and security

- API group auth order: `Authorization: Bearer <personal access token>` -> OAuth2 access token (`league/oauth2-server`) -> session cookie (if `cookies` is not `false`).
- Personal access tokens: users manage them at `/user/personalaccesstokens.php`; requires `moodle/api:createtoken` (5.3).
- OAuth2 server endpoints live under `/oauth2` (`/authorize`, `/token`, `/revoke`, ...); clients are managed by `\core\oauth2\server\client_manager` / admin UI (5.3). A client-credentials token with no user logs in as the **system user** — scope it tightly.
- Scope failure returns an OAuth2 `access_denied` error with a hint naming missing scopes. Scopes never replace capabilities: always `require_capability()` inside the method.
- Token requests carry no sesskey. For cookie-session write actions in `route\controller` pages, check `\core\router\util::require_sesskey($request)`.
- Always `format_string()` / `format_text()` user content with its context before returning it.

## Page controllers and shims (5.0+)

```php
<?php
namespace local_example\route\controller;

use core\router\route;
use Psr\Http\Message\ResponseInterface;

class item_page {
    use \core\router\route_controller; // optional helpers: redirect(), redirect_to_callable(), page_not_found()

    #[route(path: '/item/{itemid}', pathtypes: [new \core\router\schema\parameters\path_parameter(
        name: 'itemid', type: \core\param::INT,
    )])]
    public function view(ResponseInterface $response, int $itemid): ResponseInterface {
        global $OUTPUT, $PAGE;
        $PAGE->set_url(\core\router\util::get_path_for_callable(__METHOD__, ['itemid' => $itemid]));
        // require_login(), capability checks, render...
        $response->getBody()->write($OUTPUT->header() . $OUTPUT->footer());
        return $response;
    }
}
```

Shim the legacy URL (`local/example/view.php?id=5`) in a `classes/route/shim/` class using `route_controller`, then reduce `view.php` to `require_once('../../r.php');`:

```php
// Shim paths are relative to the component dir: '/view.php' -> /local/example/view.php
#[route(path: '/view.php', queryparams: [
    new \core\router\schema\parameters\query_parameter(name: 'id', type: \core\param::INT, required: true),
])]
public function view(ServerRequestInterface $request, ResponseInterface $response): ResponseInterface {
    $params = $request->getQueryParams();
    return self::redirect_to_callable($request, $response,
        [\local_example\route\controller\item_page::class, 'view'],
        pathparams: ['itemid' => $params['id']], excludeparams: ['id']);
}
```

## Dependency injection

Typed method args not matching a request attribute are resolved from `\core\di` (e.g. `\core\output\mustache_template_source_loader $loader`). Since 5.3 property injection is the recommended approach in controllers (MDL-89528):

```php
class items {
    #[\DI\Attribute\Inject]
    private \core\formatting $formatter; // not readonly: populated after construction
}
```

`\core\di::make()` (5.3) builds a fresh instance per call; `\core\di::get()` returns the shared one. Never inject `ContainerInterface`. Mock in tests with `\core\di::set()`.

## Testing routes

```php
<?php
namespace local_example\route\api;

use core\tests\router\route_testcase;

#[\PHPUnit\Framework\Attributes\CoversClass(items::class)]
final class items_test extends route_testcase {
    public function test_get_item(): void {
        $this->resetAfterTest();
        $this->setAdminUser();
        $item = /* create via your plugin generator */;

        $this->add_class_routes_to_route_loader(items::class); // before get_router()/process_*
        // The mocking loader omits the component segment: request "/items/{id}".
        $response = $this->process_api_request('GET', "/items/{$item->id}");

        $this->assert_valid_response($response, 200);
        $this->assertEquals($item->id, $this->decode_response($response)->id);
    }

    public function test_scopes(): void {
        $this->assert_route_required_scopes([['local_example:item:read']], [items::class, 'get_item']);
        $this->assert_route_not_authorized_with_scopes(['local_example:item:write'], [items::class, 'get_item']);
    }
}
```

Other helpers: `process_request($method, $path, $prefix)`, `create_request()`, `assert_access_denied_response()`, `assert_not_found_response()`, `assert_invalid_parameter_response()`, `assert_route_is_scoped()`, `assert_route_is_unscoped()`, `assert_route_authorized_with_scopes()`.

## Routes vs external functions

| Need | Use |
|---|---|
| Mobile app, `core/ajax`, existing `wstoken` clients | External function (`db/services.php`) |
| Resource-oriented REST, HTTP verbs, OpenAPI docs | `route\api` |
| Third-party integration with OAuth2 / PATs and least-privilege scopes | `route\api` + `#[scopeset]` (5.3+) |
| Clean URL for a UI page | `route\controller` (+ `route\shim` for old URLs) |

Both can coexist: keep business logic in a shared class called from each.

## Moodle version notes

| Moodle | Routing changes |
|---|---|
| 4.5 | Router introduced: `r.php`, `$CFG->routerconfigured`, `route\api` group at `/api/rest/v2`, OpenAPI spec |
| 5.0 | Page routes (`route\controller`), shims (`route\shim`), `require_login` option; test base moved to `\core\tests\router\route_testcase` (MDL-83968) |
| 5.1 | Code moves under `public/` (`public/r.php`, `public/lib/classes/router/`); shortlinks group `/s/` |
| 5.2 | More mapped params: `query_course`, `query_coursemodule`, `path_coursemodule`, `path_section` |
| 5.3 LTS | OAuth2 server (`/oauth2`), personal access tokens, `#[scopeset]` / `#[unscoped_resource]` enforced by core test, `route_testcase` scope assertions, Swagger `oauth2RedirectUrl`, `#[\DI\Attribute\Inject]` + `di::make()` (MDL-89528) |

## Common Mistakes

| Mistake | Fix |
|---|---|
| API route without `#[scopeset]`/`#[unscoped_resource]` | Add one; core PHPUnit fails otherwise (5.3) |
| `scopes:` argument inside `#[route]` | Rejected with `coding_exception` in 5.3 — use `#[scopeset]` |
| Empty `#[scopeset()]` | Throws; use `#[unscoped_resource]` |
| Relying on scopes for authorisation | Scopes limit tokens only; still `require_capability()` |
| Route not found after adding class | Purge caches; check `classes/route/api/` namespace spelling |
| Testing `/api/rest/v2/...` URLs without `r.php` on a dev box | Set `routerconfigured` + rewrite, or use `/r.php/api/rest/v2/...` |
| Path param missing from `pathtypes` | Every `{placeholder}` needs a `path_parameter` for validation |
| Optional path param typed non-nullable | Use `?int $id` when default is `null` |
| Returning `json_encode()` string | Return `payload_response` so output is schema-validated |
| Adding routes after `get_router()` in tests | Add to the route loader first |
| Making `#[Inject]` properties `readonly` | Not allowed — injected after construction |
| Renaming a scope class | Breaking change for granted clients — add a new scope |

## References

- Routing: https://moodledev.io/docs/5.3/apis/subsystems/routing
- Parameters: https://moodledev.io/docs/5.3/apis/subsystems/routing/parameters
- Responses: https://moodledev.io/docs/5.3/apis/subsystems/routing/responses
- Scopes: https://moodledev.io/docs/5.3/apis/subsystems/routing/scopes
- Defining scopes: https://moodledev.io/docs/5.3/apis/subsystems/routing/defining-scopes
- Testing: https://moodledev.io/docs/5.3/apis/subsystems/routing/testing
- Dependency Injection: https://moodledev.io/docs/5.3/apis/core/di
- Source: `public/lib/classes/router/`, `public/lib/classes/route/oauth2.php`, `public/lib/tests/classes/router/route_testcase.php`
