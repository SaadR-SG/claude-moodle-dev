---
description: Use when building on Moodle's AI subsystem (core_ai, 4.5+) — writing aiprovider_* or aiplacement_* plugins, calling \core_ai\aiactions\* (generate_text, generate_image, summarise_text, explain_text) via \core_ai\manager::process_action(), process_<action> classes, provider instances and action settings, rate limits, AI policy acceptance, ai_action_register logging, privacy, and 4.5 → 5.3 changes (Anthropic provider, report_aiusage).
tools: ['codebase', 'search', 'editFiles', 'runCommands']
---
# Moodle AI Subsystem

## Overview

`core_ai` (Moodle 4.5+, code in `ai/`, `public/ai/` from 5.1) splits AI work into three parts. **Actions** (`\core_ai\aiactions\*`) are typed requests. **Placements** (`aiplacement_*`, in `ai/placement/`) own the UI and decide who may run an action where. **Providers** (`aiprovider_*`, in `ai/provider/`) are thin wrappers that turn an action into an external API call. Everything goes through `\core_ai\manager`. Golden rule: placements never know about providers, and providers never know about placements.

## When to Use

- Adding an LLM/image backend (new `aiprovider_*`)
- Exposing AI features in a new UI surface (new `aiplacement_*`)
- Calling `generate_text` / `summarise_text` etc. from your own plugin
- Debugging "No providers available", rate-limit 429s, or missing AI buttons
- Porting a 4.5 provider to 5.0+ provider instances

**Skip when:** calling an external AI API directly without `core_ai`. Don't do that: you lose admin control, logging, policy and rate limits.

## Process flow

```
placement / plugin
  -> new \core_ai\aiactions\generate_text(contextid:, userid:, prompttext:)
  -> \core\di::get(\core_ai\manager::class)->process_action($action)
       -> get_providers_for_actions([$action::class], enabledonly: true)  // ordered, enabled, configured
       -> for each provider: new aiprovider_x\process_<basename>($provider, $action)->process()
            -> $provider->is_request_allowed($action)   // rate limits
            -> query_ai_api(): array                       // your HTTP call
            -> response_<basename>::set_response_data()
       -> store_action_result(): $action->store() + ai_action_register row
       -> first successful response wins; else last failure returned
```

Manager resolves the processor by convention: `<provider namespace>\process_<action basename>`. Missing class = fatal error.

## Calling an action from your plugin

```php
use core_ai\aiactions\generate_text;
use core_ai\manager;

$context = \core\context\course::instance($courseid);
require_capability('local_example:useai', $context); // your own cap: placements/callers own access control

$manager = \core\di::get(manager::class);
if (!$manager->is_action_available(generate_text::class)) {
    throw new \moodle_exception('noaiavailable', 'local_example');
}
if (!manager::get_user_policy_status($USER->id)) {
    throw new \moodle_exception('aipolicynotaccepted', 'local_example'); // UI must collect acceptance first
}

$action = new generate_text(
    contextid: $context->id,
    userid: $USER->id,
    prompttext: $prompt,
);
$response = $manager->process_action($action); // \core_ai\aiactions\responses\response_generate_text

if (!$response->get_success()) {
    debugging($response->get_errorcode() . ': ' . $response->get_errormessage());
    return null;
}
$text = $response->get_response_data()['generatedcontent'];
```

Core actions and constructor args (all named; `contextid` first):

| Action | Extra args | Since |
|---|---|---|
| `generate_text` | `userid`, `prompttext` | 4.5 |
| `summarise_text` | `userid`, `prompttext` | 4.5 |
| `generate_image` | `userid`, `prompttext`, `quality`, `aspectratio`, `numimages`, `style` | 4.5 |
| `explain_text` | `userid`, `prompttext` | 5.0 |

Response data keys (`response_generate_text`): `id`, `fingerprint`, `generatedcontent`, `finishreason`, `prompttokens`, `completiontokens`, `model`.

## Writing a placement (`aiplacement_*`)

`ai/placement/example/classes/placement.php`:

```php
<?php
namespace aiplacement_example;

class placement extends \core_ai\placement {
    #[\Override]
    public static function get_action_list(): array { // static from 5.0; instance method in 4.5
        return [\core_ai\aiactions\summarise_text::class];
    }

    #[\Override]
    public static function is_available_in_context(\context $context): bool { // 5.3+
        return in_array($context->contextlevel, [CONTEXT_COURSE, CONTEXT_MODULE]);
    }

    #[\Override]
    public static function get_actions_available(\context $context, bool $checkcontext = true): array { // 5.3+
        return utils::get_actions_available($context, $checkcontext);
    }
}
```

Availability check (mirror `aiplacement_editor\utils`):

```php
$aimanager = \core\di::get(\core_ai\manager::class);
$ok = has_capability('aiplacement/example:summarise_text', $context)
    && $aimanager->is_action_available($actionclass)
    && $aimanager->is_action_enabled('aiplacement_example', $actionclass)
    && $aimanager->is_action_enabled_in_context($context, $actionclass); // 5.1+, honours course enableaitools
```

Also required: `db/access.php` (one cap per action, e.g. `aiplacement/example:summarise_text`), `db/services.php` + `classes/external/*` to run actions over AJAX, `classes/privacy/provider.php` (`null_provider` if you store nothing), `version.php`. Gate UI on policy with the `core_ai/policy` AMD module (`getPolicyStatus(userid)`, `acceptPolicy()`; backed by `core_ai_get_policy_status` / `core_ai_set_policy_status`).

## Writing a provider (`aiprovider_*`, 5.0+)

```
ai/provider/example/
  version.php
  classes/provider.php
  classes/abstract_processor.php        # optional shared HTTP logic
  classes/process_generate_text.php     # one per supported action
  classes/hook_listener.php
  classes/privacy/provider.php
  db/hooks.php
  lang/en/aiprovider_example.php
```

`classes/provider.php`:

```php
<?php
namespace aiprovider_example;

use Psr\Http\Message\RequestInterface;

class provider extends \core_ai\provider {
    #[\Override]
    public static function get_action_list(): array {
        return [
            \core_ai\aiactions\generate_text::class,
            \core_ai\aiactions\summarise_text::class,
        ];
    }

    #[\Override]
    public function is_provider_configured(): bool {
        return !empty($this->config['apikey']); // instance config from the provider form
    }

    #[\Override]
    public function add_authentication_headers(RequestInterface $request): RequestInterface {
        return $request->withAddedHeader('Authorization', 'Bearer ' . $this->config['apikey']);
    }
}
```

`classes/process_generate_text.php`:

```php
<?php
namespace aiprovider_example;

use core\http_client;
use GuzzleHttp\Psr7\Request;
use GuzzleHttp\RequestOptions;

class process_generate_text extends \core_ai\process_base {
    #[\Override]
    protected function query_ai_api(): array {
        $request = new Request('POST', '', ['Content-Type' => 'application/json'], json_encode([
            'model' => $this->provider->actionconfig[$this->action::class]['settings']['model'] ?? 'default',
            'prompt' => $this->action->get_configuration('prompttext'),
            'user' => $this->provider->generate_userid($this->action->get_configuration('userid')),
        ]));
        $request = $this->provider->add_authentication_headers($request);

        $response = \core\di::get(http_client::class)->send($request, [
            'base_uri' => 'https://api.example.com/v1/generate',
            RequestOptions::HTTP_ERRORS => false,
        ]);
        if ($response->getStatusCode() !== 200) {
            // 5.1+: build error arrays via core_ai\error\factory (includes 'error' key).
            return \core_ai\error\factory::create($response->getStatusCode(), $response->getReasonPhrase())
                ->get_error_details();
        }
        $body = json_decode($response->getBody()->getContents());
        return [
            'success' => true,
            'id' => $body->id,
            'fingerprint' => null,
            'generatedcontent' => $body->text,
            'finishreason' => $body->stop_reason,
            'prompttokens' => $body->usage->input_tokens,
            'completiontokens' => $body->usage->output_tokens,
            'model' => $body->model,
        ];
    }
}
```

Instance settings form, via hook. `db/hooks.php`:

```php
<?php
defined('MOODLE_INTERNAL') || die();

$callbacks = [
    [
        'hook' => \core_ai\hook\after_ai_provider_form_hook::class,
        'callback' => \aiprovider_example\hook_listener::class . '::set_form_definition_for_aiprovider_example',
    ],
];
```

`classes/hook_listener.php`:

```php
<?php
namespace aiprovider_example;

use core_ai\hook\after_ai_provider_form_hook;

class hook_listener {
    public static function set_form_definition_for_aiprovider_example(after_ai_provider_form_hook $hook): void {
        if ($hook->plugin !== 'aiprovider_example') {
            return; // hook fires for every provider
        }
        $hook->mform->addElement('passwordunmask', 'apikey', get_string('apikey', 'aiprovider_example'), ['size' => 75]);
        $hook->mform->addRule('apikey', get_string('required'), 'required', null, 'client');
    }
}
```

Values land in `$this->config` (JSON in `ai_providers.config`). Per-action settings (model, endpoint, system instruction): override static `get_action_settings(string $action, array $customdata = []): action_settings_form|bool` returning a subclass of `\core_ai\form\action_settings_form`, plus `get_action_setting_defaults()`; read them via `$this->provider->actionconfig[$action::class]['settings']`. Extra per-model fields: `\core_ai\hook\after_ai_action_settings_form_hook` + models extending `\core_ai\aimodel\base` (5.0+). See `aiprovider_openai` / `aiprovider_anthropic` in core.

## Rate limits

- 5.0+: core `ai_provider_form` adds `enableuserratelimit` / `userratelimit` / `enableglobalratelimit` / `globalratelimit` to every instance; `\core_ai\provider::is_request_allowed()` enforces them via `\core_ai\rate_limiter` (`check_user_rate_limit()`, `check_global_rate_limit()`). Don't reimplement.
- `process_base::process()` calls `is_request_allowed()` before `query_ai_api()`; a limit hit returns errorcode 429 and the manager tries the next provider instance.
- 4.5: each provider declares these as `settings.php` admin settings and implements its own `is_request_allowed()` (see 4.5 `aiprovider_openai\provider`).

## Policy acceptance

- Users must accept the site AI policy before using placements. Stored in `ai_policy_register`, cached in `core/ai_policy`.
- `manager::get_user_policy_status($userid)` / `manager::user_policy_accepted($userid, $contextid)`.
- Capabilities: `moodle/ai:acceptpolicy`, `moodle/ai:fetchpolicy`, `moodle/ai:fetchanyuserpolicystatus`, `moodle/ai:viewaipolicyacceptancereport`.
- `process_action()` does **not** check policy. Your placement or caller must.

## Privacy

- Core logs every call in `ai_action_register` (user, context, provider, model, tokens, errors) and the prompt/response in `ai_action_<basename>`. `core_ai\privacy\provider` handles export/delete for these. Don't duplicate them.
- Providers: declare the external system with `add_external_location_link('aiprovider_example', [...fields], 'privacy:metadata:...:externalpurpose')`. Send `$provider->generate_userid()` (SHA-256 of `siteidentifier` + userid), never the raw user id.
- Placements that store nothing: `implements \core_privacy\local\metadata\null_provider`.

## version.php

```php
<?php
defined('MOODLE_INTERNAL') || die();

$plugin->component = 'aiprovider_example';  // or 'aiplacement_example'
$plugin->version   = 2026120800;
$plugin->requires  = 2025041400;            // 5.0+ for instance-based providers; check your target branch
$plugin->maturity  = MATURITY_STABLE;
```

## Moodle version notes

| Version | Change |
|---|---|
| 4.5 LTS | `core_ai` introduced: actions `generate_text`, `generate_image`, `summarise_text`; one config per provider plugin via `settings.php` + `admin_settingspage_provider`; manager methods mostly static; `placement::get_action_list()` non-static |
| 5.0 | Provider **instances** (`ai_providers` table, `core_ai\hook\after_ai_provider_form_hook`, instance `config`/`actionconfig`); `explain_text` action; `get_action_list()` static on provider and placement; manager methods instance-based (`get_providers_for_actions`, `is_action_enabled(..., $instanceid)`); `after_ai_action_settings_form_hook`, `\core_ai\aimodel\base`; `action_settings_form` adds its own buttons |
| 5.1 | Code under `public/ai/`; `core_ai\error\factory` / `core_ai\error\base` (responses gain `error`); `manager::is_action_enabled_in_context()` and course-level `enableaitools` |
| 5.3 LTS | `aiprovider_anthropic` (Claude: generate/summarise/explain text, `x-api-key` + `anthropic-version` headers) (MDL-88674); `aiactions\base` uses `static::get_basename()` in `get_name()`, `get_description()`, `get_system_instruction()`, `get_response_classname()` so subclass overrides take effect (MDL-89357); `prompttokens`/`completiontokens` moved from `ai_action_*` child tables to `ai_action_register` (MDL-89123); `ai_action_register.courseid` + `report_aiusage` with `report/aiusage:view` / `report/aiusage:viewown` (MDL-80893); `placement::is_available_in_context()` / `get_actions_available()` |

## Common Mistakes

| Mistake | Fix |
|---|---|
| Calling the vendor API directly from a plugin | Build an action and use `manager::process_action()` |
| Placement referencing a specific provider | Never. Manager picks enabled, configured instances in admin order |
| Provider doing capability checks | Access control belongs to the placement/caller |
| No `process_<action>` class for an action in `get_action_list()` | Manager instantiates it by name. Add one per action |
| `is_provider_configured()` not overridden | Defaults to `false`. Provider is silently skipped |
| Hook listener without `$hook->plugin !== 'aiprovider_x'` guard | Your fields appear on every provider's form |
| Assuming `process_action()` enforces AI policy | It doesn't. Check `get_user_policy_status()` / use `core_ai/policy` |
| Reading tokens from `ai_action_generate_text` on 5.3 | Moved to `ai_action_register` (MDL-89123) |
| Using `get_config('aiprovider_x', ...)` in a 5.0+ provider | Use `$this->config` / `$this->actionconfig` (per instance) |
| Sending `$USER->id` or email to the vendor | Use `$provider->generate_userid()`; declare external location in privacy |
| Ignoring `get_success()` | Failed responses still return; check and show `get_errormessage()` |
| Placement without `aiplacement/<name>:<action>` caps | Define one per action in `db/access.php` and check it |

## References

- AI subsystem overview: https://moodledev.io/docs/5.3/apis/subsystems/ai
- AI plugins: https://moodledev.io/docs/5.3/apis/plugintypes/ai
- Providers: https://moodledev.io/docs/5.3/apis/plugintypes/ai/provider
- Placements: https://moodledev.io/docs/5.3/apis/plugintypes/ai/placement
- 4.5 provider docs (settings.php model): https://moodledev.io/docs/4.5/apis/plugintypes/ai/provider
- Hooks API: https://moodledev.io/docs/5.3/apis/core/hooks
- Privacy API: https://moodledev.io/docs/5.3/apis/subsystems/privacy
