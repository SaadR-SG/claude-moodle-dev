# Moodle Development Prompts (agent-agnostic)

Drop these into any LLM coding assistant. Each section is self-contained.

## Skills (load on relevant tasks)

### moodle-accessibility

> Use when ensuring Moodle plugin UI meets WCAG 2.1 AA — semantic HTML in Mustache, ARIA via core helpers, keyboard navigation, color contrast in SCSS, focus management in modals, screen reader testing, and Pa11y/axe automation.

# Moodle Accessibility (WCAG 2.1 AA)

## Overview

Moodle targets WCAG 2.1 AA. UI in plugins must follow same standard for inclusion. Boost theme + Bootstrap 5 + Moodle's component library do most of the heavy lifting — your job is to use them correctly.

## When to Use

- Building any UI (Mustache template, modal, custom form element)
- Reviewing PR for accessibility regression
- Submission to moodle.org plugin directory (a11y is reviewed)
- Responding to a user-reported a11y bug

## Top rules

1. **Use semantic HTML**: `<button>` for actions, `<a>` for navigation, `<h1>`–`<h6>` in order
2. **Every interactive element keyboard-reachable** with visible `:focus`
3. **Every image** has `alt`; decorative images: `alt=""`
4. **Color contrast** ≥ 4.5:1 (text), 3:1 (UI components)
5. **Forms**: `<label for>` linked to every input
6. **Don't use color alone** to convey meaning
7. **Modals trap focus**, restore on close

## Semantic Mustache

```mustache
{{! BAD }}
<div class="btn" onclick="...">Save</div>

{{! GOOD }}
<button type="submit" class="btn btn-primary">{{#str}}save, core{{/str}}</button>
```

Headings:

```mustache
<h2 id="ann-heading">{{#str}}announcements, local_example{{/str}}</h2>
<section aria-labelledby="ann-heading">...</section>
```

Skip levels = WCAG fail. `<h2>` then `<h4>` is wrong.

## Forms — formslib

`MoodleQuickForm` outputs `<label for>` automatically. Don't bypass:

```php
$mform->addElement('text', 'name', get_string('name', 'local_example'));
$mform->setType('name', PARAM_TEXT);
$mform->addRule('name', null, 'required', null, 'client');

// Help button — adds aria-described relationship
$mform->addHelpButton('name', 'name', 'local_example');
```

For required fields, `addRule('required')` adds `aria-required="true"`.

## Buttons / links

| Element | Use for |
|---------|---------|
| `<button type="submit">` | Form submit |
| `<button type="button">` | JS action |
| `<a href="...">` | Navigation to a URL |

Never `<a href="#" onclick>` — use `<button>`. Never `<div role="button">` unless you also handle keyboard (Enter + Space) and focus.

## Icons

```mustache
{{#pix}}t/edit, core, {{#str}}edit, core{{/str}}{{/pix}}
```

Pix renderer outputs `<img alt="...">` with the title as alt. For decorative icons accompanying visible text:

```mustache
<button>
  {{#pix}}t/edit, core{{/pix}}<span class="visually-hidden"></span>
  {{#str}}edit, core{{/str}}
</button>
```

Bootstrap 5: `.visually-hidden` (was `.sr-only` in BS4).

## Color contrast

Boost defines `$primary`, `$secondary`, etc. Don't override to low-contrast values.

```scss
// theme/yourtheme/scss/post.scss
$primary: #0f6fc5;     // contrast vs white = 5.13:1 ✓
$danger:  #d9534f;     // contrast vs white = 3.34:1 ✗ — fails AA for text
```

Test: https://webaim.org/resources/contrastchecker/

Don't rely on color only:

```mustache
{{! BAD — color only }}
<span class="text-danger">{{name}}</span>

{{! GOOD — icon + color }}
<span class="text-danger">
  {{#pix}}t/error, core, {{#str}}invalid, local_example{{/str}}{{/pix}}
  {{name}}
</span>
```

## Tables

```mustache
<table class="table">
  <caption>{{#str}}attendance, local_example{{/str}}</caption>
  <thead>
    <tr>
      <th scope="col">{{#str}}user, core{{/str}}</th>
      <th scope="col">{{#str}}status, core{{/str}}</th>
    </tr>
  </thead>
  <tbody>
    {{#rows}}
    <tr>
      <th scope="row">{{name}}</th>
      <td>{{status}}</td>
    </tr>
    {{/rows}}
  </tbody>
</table>
```

`html_table` from `lib/outputcomponents.php` renders accessibly:

```php
$table = new \html_table();
$table->head = [get_string('name'), get_string('status')];
$table->headspan = [1, 1];
$table->caption = get_string('attendance', 'local_example');
echo \html_writer::table($table);
```

## ARIA — minimal use

Native HTML > ARIA. Only add ARIA when no native equivalent.

```mustache
{{! tab pattern — needs ARIA }}
<div role="tablist" aria-label="{{#str}}sections, local_example{{/str}}">
  <button role="tab" aria-selected="true" aria-controls="panel-1" id="tab-1">One</button>
  <button role="tab" aria-selected="false" aria-controls="panel-2" id="tab-2">Two</button>
</div>
<div role="tabpanel" id="panel-1" aria-labelledby="tab-1">...</div>
```

Bootstrap 5 tab JS handles arrow keys. Don't reimplement.

## Modals

Use `core/modal` — handles focus trap, ESC key, focus restore on close.

```javascript
import Modal from 'core/modal';

const modal = await Modal.create({
    title: await getString('confirm', 'core'),
    body: await Templates.render('local_example/confirm', {}),
    show: true,
    removeOnClose: true,
});
// focus auto-traps inside; on close, focus returns to trigger element
```

Custom focus management:

```javascript
import {trapFocus} from 'core/local/aria/focusmanager';
const release = trapFocus(modalEl);
// ... when closing:
release();
triggerEl.focus();
```

## Live regions (toasts, async updates)

```javascript
import {add as addToast} from 'core/toast';
addToast('Saved', {type: 'success'});
```

`core/toast` uses `aria-live="polite"`. For urgent alerts: `aria-live="assertive"` (sparingly — interrupts screen readers).

## Keyboard

Every interactive control:
- Focusable in source order (don't `tabindex="0"` everything)
- Activated with Enter / Space
- Visible focus ring (don't `outline: 0` without replacement)
- Custom widgets follow [WAI-ARIA Authoring Practices](https://www.w3.org/WAI/ARIA/apg/patterns/)

## Screen reader testing

| OS | SR | Browser |
|----|----|---------|
| Windows | NVDA (free) | Firefox |
| macOS | VoiceOver | Safari |
| Linux | Orca | Firefox |
| iOS | VoiceOver | Safari |
| Android | TalkBack | Chrome |

Quick checks:
- Tab through entire UI — every interactive element reachable
- Use SR-only — does the experience make sense?
- Resize text 200% — layout still works?
- Disable CSS — content order still meaningful?

## Automation

```bash
# axe-core via Puppeteer
npm install -g @axe-core/cli
axe http://localhost:8000/local/example/

# Pa11y
npm install -g pa11y
pa11y --standard WCAG2AA http://localhost:8000/local/example/
```

CI integration: run on PRs against staging.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| `<div onclick>` | `<button>` |
| Missing `alt` on `<img>` | Add — `alt=""` if decorative |
| `placeholder` as label | Add real `<label for>` |
| `outline: 0` no replacement | Restore visible focus indicator |
| Heading level skip | Sequential `<h1>`/`<h2>`/`<h3>` |
| Link text "click here" / "more" | Descriptive (`Edit user "Alice"`) |
| `role="button"` without keyboard | Use `<button>` instead |
| Color-only error indication | Add icon + text |
| Color contrast < 4.5:1 | Adjust SCSS palette |
| Modal without focus trap | Use `core/modal` |
| `aria-label` on a `<div>` with no role | Either add role or use text instead |
| `aria-hidden="true"` on focusable element | Either unhide or remove from tab order |

## Plugin directory review

moodle.org reviewers run a11y checks. Common rejection reasons:
- New custom modal without focus trap
- Hard-coded colors failing AA contrast
- Custom widgets without ARIA / keyboard
- Missing `<label>` on form fields

## References

- Accessibility: https://moodledev.io/general/development/policies/accessibility
- WCAG 2.1: https://www.w3.org/TR/WCAG21/
- WAI-ARIA APG: https://www.w3.org/WAI/ARIA/apg/
- Boost a11y: https://docs.moodle.org/dev/Boost_-_Accessibility
- pix renderer: https://moodledev.io/docs/apis/subsystems/output#pix-icons


---

### moodle-ai-subsystem

> Use when building on Moodle's AI subsystem (core_ai, 4.5+) — writing aiprovider_* or aiplacement_* plugins, calling \core_ai\aiactions\* (generate_text, generate_image, summarise_text, explain_text) via \core_ai\manager::process_action(), process_<action> classes, provider instances and action settings, rate limits, AI policy acceptance, ai_action_register logging, privacy, and 4.5 → 5.3 changes (Anthropic provider, report_aiusage).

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


---

### moodle-amd-javascript

> Use when writing JavaScript for Moodle — AMD modules, ES6 source, grunt build, RequireJS loading, core/ajax + core/str + core/templates + core/modal + core/notification, Mustache template hydration, and AMD unit tests.

# Moodle AMD JavaScript

## Overview

Moodle uses AMD (RequireJS) for browser JS. Source goes in `<plugin>/amd/src/*.js` (ES6+), built into minified AMD in `amd/build/*.min.js` via `grunt`. Never edit `amd/build/` directly. Modules import Moodle core helpers via string IDs (`core/ajax`, `core/str`, `core/templates`).

## When to Use

- Adding interactive JS to a plugin
- Calling a web service from the browser (`core/ajax`)
- Rendering a Mustache template client-side
- Showing a modal, notification, or toast
- Building a custom AMD module + grunt config
- Debugging "module not found" / "build out of date" warnings

**Skip when:** writing pure backend PHP — use `moodle-plugin-development`.

## File layout

```
<plugin>/
  amd/
    src/
      foo.js              # ES6 source — edit this
      bar.js
    build/                # generated; commit but never hand-edit
      foo.min.js
      foo.min.js.map
```

Module ID at runtime = `<component>/<filename>` (no extension):
- `local/example/amd/src/marker.js` → `local_example/marker`
- `mod/quiz/amd/src/preflight.js` → `mod_quiz/preflight`

## Module skeleton

```javascript
// amd/src/marker.js
import Ajax from 'core/ajax';
import Notification from 'core/notification';
import {get_string as getString} from 'core/str';
import Templates from 'core/templates';

const SELECTORS = {
    BUTTON: '[data-action="mark-present"]',
    ROW: '[data-region="attendance-row"]',
};

/**
 * Initialise: bind click handlers.
 *
 * @param {number} sessionid
 */
export const init = (sessionid) => {
    document.addEventListener('click', async (e) => {
        const btn = e.target.closest(SELECTORS.BUTTON);
        if (!btn) {
            return;
        }
        e.preventDefault();
        const userid = parseInt(btn.dataset.userid, 10);
        try {
            const result = await markPresent(sessionid, userid);
            const html = await Templates.render('local_example/row', result);
            const row = btn.closest(SELECTORS.ROW);
            Templates.replaceNode(row, html, '');
        } catch (err) {
            Notification.exception(err);
        }
    });
};

const markPresent = (sessionid, userid) => {
    const request = Ajax.call([{
        methodname: 'local_example_mark_present',
        args: {sessionid, userid},
    }]);
    return request[0];
};
```

## Loading from PHP

```php
$PAGE->requires->js_call_amd('local_example/marker', 'init', [$sessionid]);
```

The third argument array is JSON-encoded and passed to your `init` function.

## grunt build

Moodle ships a root `Gruntfile.js`. From Moodle root:

```bash
nvm use                # uses .nvmrc — match Moodle's required Node
npm ci
npx grunt amd          # build all AMD
npx grunt amd --root=local/example   # only your plugin
npx grunt watch        # rebuild on change
```

Build also runs ESLint + minification. `amd/build/*.min.js` and `*.min.js.map` are commit-required (Moodle plugin policy).

## Common core modules

| Module | Use |
|--------|-----|
| `core/ajax` | Call web services |
| `core/str` | Load lang strings (`getString('foo', 'local_example')`) |
| `core/templates` | Render Mustache (`render`, `renderForPromise`, `replaceNode`, `appendNodeContents`) |
| `core/notification` | Toasts, alerts, exception handling (`Notification.exception(err)`) |
| `core/modal` (Moodle 4.3+) | Replaces `core/modal_factory` |
| `core/modal_factory` | (deprecated 4.3+) — use `core/modal` |
| `core/toast` | Bootstrap-style ephemeral toasts (`add(msg, {type})`) |
| `core/pending` | Mark async work pending — required for Behat to wait |
| `core/event` | Custom DOM events for cross-module pub/sub |
| `core/log` | Console logging (silenced in production) |
| `core/fragment` | Server-rendered HTML fragments via `mod_x_output_fragment_*` |
| `core/url` | Build Moodle URLs |
| `core/config` | Access `M.cfg` (wwwroot, sesskey) safely |

## Mustache template + JS pair

```php
// PHP
$data = ['items' => $items, 'sesskey' => sesskey()];
echo $OUTPUT->render_from_template('local_example/list', $data);
$PAGE->requires->js_call_amd('local_example/list', 'init');
```

```mustache
{{! templates/list.mustache }}
<ul data-region="item-list">
  {{#items}}
  <li data-id="{{id}}">{{name}}</li>
  {{/items}}
</ul>
```

```javascript
// amd/src/list.js
import {get_strings as getStrings} from 'core/str';

export const init = async () => {
    const [confirmTitle, confirmBody] = await getStrings([
        {key: 'confirm', component: 'core'},
        {key: 'confirmdelete', component: 'local_example'},
    ]);
    // ...
};
```

## Pending — make Behat wait

Whenever JS does async work, mark it pending so Behat's `I wait until the page is ready` actually waits:

```javascript
import Pending from 'core/pending';

const pending = new Pending('local_example/marker:save');
try {
    await markPresent(...);
} finally {
    pending.resolve();
}
```

Without `Pending`, Behat scenarios are flaky.

## Modal (Moodle 4.3+)

```javascript
import Modal from 'core/modal';
import ModalEvents from 'core/modal_events';

const modal = await Modal.create({
    title: 'Confirm',
    body: Templates.render('local_example/confirm', data),
    show: true,
    removeOnClose: true,
});
modal.getRoot().on(ModalEvents.save, () => { /* handler */ });
```

## ESLint / coding style

Moodle ships `.eslintrc` in root. Run:

```bash
npx grunt eslint --root=local/example
```

Rules:
- ES2018+ source, transpile via grunt
- Prefer `const`/`let`, never `var`
- Arrow functions for callbacks
- JSDoc on every exported function (`@param`, `@return`)
- 4-space indent
- Single quotes for strings
- Semicolons mandatory
- No `console.log` (use `core/log`)

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Editing `amd/build/*.min.js` | Edit `amd/src/*.js`, run `npx grunt amd` |
| Forgetting to commit `amd/build/` | Plugin policy — commit both src + build |
| Wrong module ID (`local_example/amd/marker`) | Use `local_example/marker` (no `amd/`) |
| `require(['jquery'], ...)` syntax | Use ES6 imports — grunt transpiles to AMD |
| No `Pending` around async | Behat scenarios flake — wrap with `core/pending` |
| Hard-coded strings | Load via `core/str` so they translate |
| `core/modal_factory` in 4.3+ | Switch to `core/modal` |
| Not passing args to `js_call_amd` | Args become `init(arg1, arg2)` parameters |
| Building with wrong Node version | `nvm use` from Moodle root respects `.nvmrc` |
| `M.cfg.wwwroot` directly | Import `core/config` for safe access |

## Calling web services

```javascript
import Ajax from 'core/ajax';

const requests = Ajax.call([
    {methodname: 'local_example_get_items', args: {courseid: 5}},
    {methodname: 'local_example_get_users', args: {courseid: 5}},
]);
const [items, users] = await Promise.all(requests);
```

Methods must be declared `'ajax' => true` in `db/services.php`. The web service token is auto-attached from session (no manual sesskey for AJAX).

## Testing AMD

Moodle's AMD has limited unit-test infrastructure. Options:
- **Manual** — load page, interact, watch console (`Notification.exception` surfaces errors)
- **Behat with `@javascript`** — full browser testing
- **Jest** (Moodle 4.4+) — `npx grunt jest` runs `tests/jest/*.test.js` if present

## References

- JavaScript modules: https://moodledev.io/docs/apis/subsystems/javascript-modules
- AMD: https://moodledev.io/docs/apis/subsystems/javascript-modules#amd-modules
- Templates JS: https://moodledev.io/docs/apis/subsystems/output/templates#using-templates-from-javascript
- core/ajax: https://moodledev.io/docs/apis/subsystems/external/writing-a-service#calling-from-javascript
- Modal: https://moodledev.io/docs/apis/subsystems/output/modal
- Coding style: https://moodledev.io/general/development/policies/codingstyle/javascript


---

### moodle-backup-restore

> Use when adding or fixing Moodle backup/restore support in a plugin — backup/moodle2/ tasks and stepslib files, backup_nested_element, set_source_table, annotate_ids, annotate_files, userinfo, restore_path_element, process_* methods, apply_activity_instance, set_mapping, get_mappingid, add_related_files, encode_content_links, decode rules, restore log rules, backup_local_plugin, block/qtype/format backup, and backup_controller/restore_controller tests.

# Moodle Backup & Restore API

## Overview

Backup runs a *plan* of *tasks*, each made of *steps*. A plugin supplies one task class plus a structure step that maps DB rows to XML (`backup_nested_element` tree). Restore mirrors it: a task plus a structure step that registers `restore_path_element`s and handles each via `process_<name>()`. Old ids are mapped to new ids through the `backup_ids` temp table (`set_mapping` / `get_mappingid`). All files live in `<plugin>/backup/moodle2/` — backup and restore share the folder.

## When to Use

- New activity module needs duplicate / import / course backup support
- Restored activity loses user data, files, or has broken internal links
- Local plugin, course format, block or question type must attach data to a course backup
- Writing PHPUnit coverage for a backup/restore round-trip

**Skip when:** you need GDPR export/deletion — that is the Privacy API (`moodle-privacy-gdpr`).

## File layout (activity module `mod_foobar`)

```
mod/foobar/
  lib.php                                         # foobar_supports(): FEATURE_BACKUP_MOODLE2 => true
  backup/moodle2/
    backup_foobar_activity_task.class.php         # class backup_foobar_activity_task
    backup_foobar_stepslib.php                    # class backup_foobar_activity_structure_step
    restore_foobar_activity_task.class.php        # class restore_foobar_activity_task
    restore_foobar_stepslib.php                   # class restore_foobar_activity_structure_step
```

Without `FEATURE_BACKUP_MOODLE2 => true` in `foobar_supports()` the module is silently skipped (and cannot be duplicated).

## Backup task

```php
<?php
defined('MOODLE_INTERNAL') || die();

require_once($CFG->dirroot . '/mod/foobar/backup/moodle2/backup_foobar_stepslib.php');

class backup_foobar_activity_task extends backup_activity_task {
    protected function define_my_settings() {}

    protected function define_my_steps() {
        $this->add_step(new backup_foobar_activity_structure_step('foobar_structure', 'foobar.xml'));
    }

    public static function encode_content_links($content) {
        global $CFG;
        $base = preg_quote($CFG->wwwroot, '/');

        $search = "/(" . $base . "\/mod\/foobar\/index.php\?id\=)([0-9]+)/";
        $content = preg_replace($search, '$@FOOBARINDEX*$2@$', $content);

        $search = "/(" . $base . "\/mod\/foobar\/view.php\?id\=)([0-9]+)/";
        $content = preg_replace($search, '$@FOOBARVIEWBYID*$2@$', $content);

        return $content;
    }
}
```

## Backup structure step

```php
<?php
class backup_foobar_activity_structure_step extends backup_activity_structure_step {
    protected function define_structure() {
        $userinfo = $this->get_setting_value('userinfo');

        // 1. Elements: (name, attributes, final elements). Never list the parent FK column.
        $foobar = new backup_nested_element('foobar', ['id'], [
            'name', 'intro', 'introformat', 'grade', 'timeopen', 'timemodified']);
        $entries = new backup_nested_element('entries');
        $entry = new backup_nested_element('entry', ['id'], [
            'userid', 'groupid', 'text', 'textformat', 'timecreated']);

        // 2. Tree.
        $foobar->add_child($entries);
        $entries->add_child($entry);
        // 3. Sources. Settings-only data always; user data only when userinfo is on.
        $foobar->set_source_table('foobar', ['id' => backup::VAR_ACTIVITYID]);
        if ($userinfo) {
            $entry->set_source_table('foobar_entries', ['foobarid' => backup::VAR_PARENTID], 'id ASC');
        }

        // 4. Annotate referenced ids so users/groups/scales are included and remapped.
        $entry->annotate_ids('user', 'userid');
        $entry->annotate_ids('group', 'groupid');

        // 5. Files: (component, filearea, itemid element name or null).
        $foobar->annotate_files('mod_foobar', 'intro', null);   // Area without itemid.
        $entry->annotate_files('mod_foobar', 'entry', 'id');    // itemid = entry id.
        return $this->prepare_activity_structure($foobar);
    }
}
```

- `backup::VAR_PARENTID` = id of the nearest parent element; `'../../id'` also works. Others: `VAR_COURSEID`, `VAR_MODID` (cmid), `VAR_CONTEXTID`.
- `set_source_sql($sql, $params)` for joins; wrap literal params with `backup_helper::is_sqlparam($value)`.

## Restore task

```php
<?php
defined('MOODLE_INTERNAL') || die();

require_once($CFG->dirroot . '/mod/foobar/backup/moodle2/restore_foobar_stepslib.php');

class restore_foobar_activity_task extends restore_activity_task {
    protected function define_my_settings() {}

    protected function define_my_steps() {
        $this->add_step(new restore_foobar_activity_structure_step('foobar_structure', 'foobar.xml'));
    }

    // (table, text fields, mapping name of the row).
    public static function define_decode_contents() {
        return [
            new restore_decode_content('foobar', ['intro'], 'foobar'),
            new restore_decode_content('foobar_entries', ['text'], 'foobar_entry'),
        ];
    }

    public static function define_decode_rules() {
        return [
            new restore_decode_rule('FOOBARVIEWBYID', '/mod/foobar/view.php?id=$1', 'course_module'),
            new restore_decode_rule('FOOBARINDEX', '/mod/foobar/index.php?id=$1', 'course'),
        ];
    }

    public static function define_restore_log_rules() {
        return [
            new restore_log_rule('foobar', 'add', 'view.php?id={course_module}', '{foobar}'),
            new restore_log_rule('foobar', 'update', 'view.php?id={course_module}', '{foobar}'),
            new restore_log_rule('foobar', 'view', 'view.php?id={course_module}', '{foobar}'),
        ];
    }

}
```

Optional: `define_restore_log_rules_for_course()` for course-level entries (cmid = 0), e.g. `'view all'`. The base class throws `coding_exception` if `define_decode_contents()`, `define_decode_rules()` or `define_restore_log_rules()` are missing — return `[]` when there is nothing to declare.

## Restore structure step

```php
<?php
class restore_foobar_activity_structure_step extends restore_activity_structure_step {
    protected function define_structure() {
        $paths = [];
        $userinfo = $this->get_setting_value('userinfo');

        $paths[] = new restore_path_element('foobar', '/activity/foobar');
        if ($userinfo) {
            $paths[] = new restore_path_element('foobar_entry', '/activity/foobar/entries/entry');
        }

        return $this->prepare_activity_structure($paths);
    }

    protected function process_foobar($data) {
        global $DB;
        $data = (object)$data;
        $data->course = $this->get_courseid();
        $data->timeopen = $this->apply_date_offset($data->timeopen);

        $newitemid = $DB->insert_record('foobar', $data);
        $this->apply_activity_instance($newitemid);   // Sets 'foobar' mapping + cm instance.
    }

    protected function process_foobar_entry($data) {
        global $DB;
        $data = (object)$data;
        $oldid = $data->id;

        $data->foobarid = $this->get_new_parentid('foobar');
        $data->userid = $this->get_mappingid('user', $data->userid);
        $data->groupid = $this->get_mappingid('group', $data->groupid);

        $newitemid = $DB->insert_record('foobar_entries', $data);
        // 4th arg true = this mapping carries files (needed by add_related_files below).
        $this->set_mapping('foobar_entry', $oldid, $newitemid, true);
    }

    protected function after_execute() {
        $this->add_related_files('mod_foobar', 'intro', null);
        $this->add_related_files('mod_foobar', 'entry', 'foobar_entry');
    }
}
```

- Path element name `X` → method `process_X()`. Path mirrors XML: `/activity/<root>/<wrapper>/<element>`.
- `get_mappingid($itemname, $oldid, $ifnotfound = false)` returns `$ifnotfound` when the target was not restored (e.g. user excluded) — handle that instead of inserting `0`/`false` blindly.
- Scales are stored negative: `-($this->get_mappingid('scale', abs($data->scale)))` (see `mod_forum`).
- `after_restore()` runs once the whole course is restored — use it for fixups that need other activities' mappings.

## Other plugin types

**Blocks** — `blocks/<name>/backup/moodle2/backup_<name>_block_task.class.php` extends `backup_block_task`; implement `define_my_settings()`, `define_my_steps()`, `get_fileareas()` (e.g. `['content']`), `get_configdata_encoded_attributes()` (e.g. `['text']`), `encode_content_links()`. Restore: `restore_<name>_block_task` extends `restore_block_task` with the same file/config methods plus `define_decode_contents()` / `define_decode_rules()`. Blocks with own tables use `backup_block_structure_step` / `prepare_block_structure()`.

**Local plugins** — attach to a connection point; method name is `define_<element>_plugin_structure()`. Points include `course`, `section`, `module`, `grade_item`, `question`.

`local/foo/backup/moodle2/backup_local_foo_plugin.class.php`:

```php
<?php
class backup_local_foo_plugin extends backup_local_plugin {
    protected function define_course_plugin_structure() {
        $plugin = $this->get_plugin_element();
        $wrapper = new backup_nested_element($this->get_recommended_name());
        $plugin->add_child($wrapper);

        $setting = new backup_nested_element('setting', ['id'], ['name', 'value']);
        $wrapper->add_child($setting);
        $setting->set_source_table('local_foo', ['courseid' => backup::VAR_COURSEID]);

        return $plugin;
    }
}
```

`local/foo/backup/moodle2/restore_local_foo_plugin.class.php`:

```php
<?php
class restore_local_foo_plugin extends restore_local_plugin {
    protected function define_course_plugin_structure() {
        return [new restore_path_element('local_foo_setting', $this->get_pathfor('/setting'))];
    }

    public function process_local_foo_setting($data) {
        global $DB;
        $data = (object)$data;
        $data->courseid = $this->task->get_courseid();
        $DB->insert_record('local_foo', $data);
    }
}
```

`get_pathfor('/setting')` resolves to `/course/plugin_local_foo_course/setting`, matching `get_recommended_name()`. Restore plugins also get `after_execute_<element>()` / `after_restore_<element>()` hooks (e.g. `after_restore_course()`). Admin tools use the same pattern via `backup_tool_plugin` / `restore_tool_plugin`.

**Course formats** — `backup_format_<name>_plugin` / `restore_format_<name>_plugin` in `course/format/<name>/backup/moodle2/`; connection points `course`, `section`, `module`. See `format_weeks`.

**Question types** — `backup_qtype_<name>_plugin` extends `backup_qtype_plugin`, `restore_qtype_<name>_plugin` extends `restore_qtype_plugin`, both implementing `define_question_plugin_structure()`. Use `get_plugin_element(null, '../../qtype', '<name>')`, `add_question_question_answers()`, and only insert rows when `get_mappingid('question_created', $oldquestionid)` is set. Copy `qtype_truefalse`.

## Testing a round-trip

Duplicate-style (no user data, no zip) — the pattern used by core activity duplication:

```php
global $USER, $CFG;
require_once($CFG->dirroot . '/backup/util/includes/backup_includes.php');
require_once($CFG->dirroot . '/backup/util/includes/restore_includes.php');
$bc = new backup_controller(backup::TYPE_1ACTIVITY, $cm->id, backup::FORMAT_MOODLE,
    backup::INTERACTIVE_NO, backup::MODE_IMPORT, $USER->id);
$backupid = $bc->get_backupid();
$bc->execute_plan();
$bc->destroy();
$rc = new restore_controller($backupid, $targetcourse->id, backup::INTERACTIVE_NO,
    backup::MODE_IMPORT, $USER->id, backup::TARGET_CURRENT_ADDING);
$this->assertTrue($rc->execute_precheck());
$rc->execute_plan();
$rc->destroy();
```

With user data (`MODE_IMPORT` never includes users) — full course backup, as in core `restore_date_testcase`:

```php
$CFG->backup_file_logger_level = backup::LOG_NONE;
set_config('backup_general_users', 1, 'backup');
$bc = new backup_controller(backup::TYPE_1COURSE, $course->id, backup::FORMAT_MOODLE,
    backup::INTERACTIVE_NO, backup::MODE_GENERAL, $USER->id);
$bc->execute_plan();
$file = $bc->get_results()['backup_destination'];
$file->extract_to_pathname(get_file_packer('application/vnd.moodle.backup'),
    $CFG->dataroot . '/temp/backup/test-restore-course');
$bc->destroy();
$newcourseid = restore_dbops::create_new_course($course->fullname, $course->shortname . '_2', $course->category);
$rc = new restore_controller('test-restore-course', $newcourseid, backup::INTERACTIVE_NO,
    backup::MODE_GENERAL, $USER->id, backup::TARGET_NEW_COURSE);
$this->assertTrue($rc->execute_precheck());
$rc->execute_plan();
$rc->destroy();
```

Then assert row counts, remapped `userid`s, files in the new context, and decoded links. For date fields, extend `restore_date_testcase` (`lib/phpunit/classes/restore_date_testcase.php`) and use `assertFieldsRolledForward()`.

## Moodle version notes

- **4.5 LTS → 5.3 LTS**: the plugin-side API (task/step classes, `backup_nested_element`, `restore_path_element`, mappings, decode rules) is unchanged. Code written for 4.5 works through 5.3.
- **5.0**: question restore hashes question data to detect duplicates (MDL-83080). Qtypes with their own id columns must implement `restore_qtype_<name>_plugin::define_excluded_identity_hash_fields()`; qtypes adding extra backup data may need `convert_backup_to_questiondata()`.
- **5.1**: backups only include questions actually used or owned by the backed-up activities; activities with question *set* references must also call `annotate_set_reference_bank_entries()`.
- **5.1+ `/public` layout**: core backup code moved to `public/backup/...` and core modules to `public/mod/...`. Plugin-side paths are unchanged: files stay in `<plugin>/backup/moodle2/`, class names are the same, and `require_once($CFG->dirroot . '/mod/foobar/...')` keeps working.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| `FEATURE_BACKUP_MOODLE2` missing from `<mod>_supports()` | Return `true` — otherwise no backup and no duplicate |
| User data backed up regardless of `userinfo` | Wrap `set_source_table()` for user tables in `if ($userinfo)` and only register those restore paths when set |
| Missing `annotate_ids('user', ...)` | Users not included → `get_mappingid('user', ...)` returns false on restore |
| Forgot `annotate_files()` for a file area | Files silently dropped; annotate every area, itemid element or `null` |
| `add_related_files()` without `set_mapping(..., true)` | Pass `$restorefiles = true` for the mapping named as itemid source |
| Inserting old ids (parent FK, userid, optionid) | Always `get_new_parentid()` / `get_mappingid()` before insert |
| No `apply_activity_instance()` in root `process_*` | Course module points at nothing; restore fails |
| `encode_content_links()` placeholder without decode rule | Links stay as `$@FOOBARVIEWBYID*12@$` — add matching `restore_decode_rule` |
| Text field missing from `define_decode_contents()` | Links in that field never decoded |
| Dates not shifted | Use `apply_date_offset()` on every timestamp that should roll forward |
| Path in `restore_path_element` doesn't match XML tree | Mirror nested element names exactly: `/activity/foobar/entries/entry` |

## References

- Backup API: https://moodledev.io/docs/apis/subsystems/backup
- Restore API: https://moodledev.io/docs/apis/subsystems/backup/restore
- Activity modules (FEATURE_ flags): https://moodledev.io/docs/apis/plugintypes/mod
- PHPUnit in Moodle: https://moodledev.io/general/development/tools/phpunit
- Reference implementations: `mod/choice`, `mod/forum` (`backup/moodle2/`), `blocks/html`, `question/type/truefalse`, `course/format/weeks`


---

### moodle-behat-testing

> Use when writing or running Behat acceptance tests for Moodle plugins. Covers feature files, custom step definitions, tags, data generators in Background, JavaScript scenarios, and Selenium/Chromedriver setup.

# Moodle Behat Testing

## Overview

Behat drives a real browser against a dedicated Moodle test site. Features live in `<plugin>/tests/behat/*.feature`. Custom steps go in `tests/behat/behat_<component>.php` extending `behat_base`. Moodle provides hundreds of built-in steps (login, course creation, navigation).

## When to Use

- Writing end-to-end / acceptance tests
- Testing JavaScript-driven UI (drag-drop, modals, AJAX)
- Reproducing bugs that need full request cycle + cookies + session
- Adding scenarios to a plugin's regression suite

**Skip when:** writing unit tests for business logic — use `moodle-phpunit-testing`.

## First-time setup

```bash
# config.php additions:
$CFG->behat_wwwroot   = 'http://localhost:8000';
$CFG->behat_dataroot  = '/var/moodledata_behat';
$CFG->behat_prefix    = 'beh_';

# Initialize test site:
php admin/tool/behat/cli/init.php

# Install + start a Selenium-compatible driver (one of):
docker run -d -p 4444:4444 selenium/standalone-chrome:latest
# or chromedriver, geckodriver

# Run:
vendor/bin/behat --config /var/moodledata_behat/behat/behat.yml \
  --tags @local_example
```

## Feature file skeleton

```gherkin
@local_example @javascript
Feature: Mark attendance
  In order to track presence
  As a teacher
  I need to mark students present

  Background:
    Given the following "courses" exist:
      | fullname | shortname |
      | Maths    | M101      |
    And the following "users" exist:
      | username | firstname | lastname |
      | teacher1 | Tina      | Teach    |
      | student1 | Sam       | Student  |
    And the following "course enrolments" exist:
      | user     | course | role           |
      | teacher1 | M101   | editingteacher |
      | student1 | M101   | student        |

  Scenario: Teacher marks a student present
    Given I log in as "teacher1"
    And I am on "Maths" course homepage
    When I follow "Attendance"
    And I click on "Mark present" "button" in the "Sam Student" "table_row"
    Then I should see "1 present" in the "Today" "fieldset"
```

Tags:
- `@<component>` — required for `--tags` filtering
- `@javascript` — uses real browser; without it, runs headless (Goutte) — fast but no JS
- `@_file_upload`, `@_switch_window`, `@_alert` — capability tags so runner can skip on incompatible drivers

## Background data generators

Moodle exposes generators as Behat steps via `behat_data_generators`:

```gherkin
Given the following "local_example > items" exist:
  | course | name        | userid    |
  | M101   | First item  | student1  |
```

To enable, declare in `tests/generator/lib.php` AND register in `tests/behat/behat_local_example.php`:

```php
public function get_creatable_entities(): array {
    return [
        'items' => [
            'singular' => 'item',
            'datagenerator' => 'item',
            'required' => ['name'],
            'switchids' => ['course' => 'courseid', 'user' => 'userid'],
        ],
    ];
}
```

Generator method:

```php
// in local_example_generator
public function create_item(array $record): \stdClass {
    // same as PHPUnit generator
}
```

## Custom step definitions

`tests/behat/behat_local_example.php`:

```php
<?php
require_once(__DIR__ . '/../../../../lib/behat/behat_base.php');

use Behat\Mink\Exception\ExpectationException;

class behat_local_example extends behat_base {

    /**
     * @Given /^there are (\d+) attendance items$/
     */
    public function there_are_n_items(int $count): void {
        $gen = \testing_util::get_data_generator()
            ->get_plugin_generator('local_example');
        for ($i = 0; $i < $count; $i++) {
            $gen->create_item();
        }
    }

    /**
     * @Then /^the attendance count should be "(\d+)"$/
     */
    public function attendance_count_should_be(int $expected): void {
        global $DB;
        $actual = $DB->count_records('local_example_items');
        if ($actual !== $expected) {
            throw new ExpectationException(
                "Expected $expected, got $actual",
                $this->getSession()
            );
        }
    }
}
```

Class name **must** match `behat_<component>`. After adding/changing steps:

```bash
php admin/tool/behat/cli/init.php    # re-scan
```

## Running

```bash
# All Behat for plugin
vendor/bin/behat --config $CFG->behat_dataroot/behat/behat.yml --tags @local_example

# Single feature
vendor/bin/behat --config ... tests/behat/mark_attendance.feature

# Single scenario (line number)
vendor/bin/behat --config ... tests/behat/mark_attendance.feature:23

# Parallel (4 runners)
php admin/tool/behat/cli/init.php --parallel=4
vendor/bin/moodle_behat_parallel_run --tags @local_example
```

## Selectors (Mink)

| Type | Example |
|------|---------|
| `link` | `I follow "Settings"` |
| `button` | `I press "Save changes"` |
| `field` | `I set the field "Name" to "X"` |
| `select` | `I set the field "Role" to "Manager"` |
| `checkbox` | `I check "Visible"` |
| `table_row` | `... in the "Alice" "table_row"` |
| `fieldset` | `... in the "General" "fieldset"` |
| `dialogue` | `... in the "Confirm" "dialogue"` |
| `css_element` | `I click on ".foo .bar" "css_element"` |
| `xpath_element` | `I click on "//button[@data-x='y']" "xpath_element"` |

## Useful built-in steps

```gherkin
And I am on the "Course 1" "course" page logged in as "teacher1"
And I navigate to "Users > Enrolment methods" in current course administration
And I should see "X" in the "block_settings" "block"
And I wait until the page is ready
And I wait "2" seconds                # avoid; prefer wait-until
And I run the scheduled task "\local_example\task\cleanup"
And I run all adhoc tasks
And the following config values are set as admin:
  | config        | value | plugin        |
  | enabled       | 1     | local_example |
```

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Adding step but not running `behat/cli/init.php` | Re-init after every PHP step change |
| Missing `@javascript` for AJAX UI | Tag scenario `@javascript` and run with browser driver |
| Hard-coded sleeps `I wait 5 seconds` | Use `I wait until ... exists/disappears` |
| Class name mismatch | Must be `behat_<component>` |
| Not switching to dialogue context | Add `in the "..." "dialogue"` selector |
| Forgetting capability tags (`@_file_upload`) | Add so runner can skip on incompatible browsers |
| Editing `behat.yml` directly | Regenerated by `init.php` — config in `config.php` instead |

## Debugging

```bash
# Save HTML+screenshot on failure
$CFG->behat_faildump_path = '/tmp/behat-fails';

# Run a single scenario in foreground browser
vendor/bin/behat --config ... --tags @mytag --stop-on-failure -v

# Pause for inspection
And I should see "this will fail"     # forces a wait you can attach to
```

## CI snippet

```yaml
- name: Behat
  run: |
    php admin/tool/behat/cli/init.php
    vendor/bin/behat --config $MOODLE_DATA/behat/behat.yml \
      --tags @local_example --format=progress
```

## References

- Behat in Moodle: https://moodledev.io/general/development/tools/behat
- Writing tests: https://moodledev.io/general/development/tools/behat/writing
- Step reference: https://moodledev.io/general/development/tools/behat/writing#step-definitions
- Data generators: https://moodledev.io/docs/apis/subsystems/testing/generators#behat


---

### moodle-events-logging

> Use when defining, triggering, observing or testing Moodle events (Events API 2) — classes/event/, \core\event\base, init() crud/edulevel/objecttable, course_module_viewed, add_record_snapshot, trigger(), db/events.php observers, logstore_standard, get_log_manager/sql_reader, redirectEvents() sinks, and log privacy.

# Moodle Events & Logging

## Overview

Events API 2 records *facts that already happened*. An event is a class under `<component>\event\` extending `\core\event\base`. Code calls `::create()` then `->trigger()`; the event manager dispatches to observers registered in `db/events.php`, and the log manager writes it to every enabled logstore (`logstore_standard` by default). The same objects power reports (logs, live logs, participation), completion, analytics, and Event monitor rules.

## When to Use

- Recording a user action for logs/reports (view, create, update, delete)
- Adding the mandatory `course_module_viewed` / `course_module_instance_list_viewed` events to an activity module
- Reacting to core or third-party actions (user enrolled, course deleted, grade updated)
- Querying historic log data from a report or task
- Writing PHPUnit tests that assert an event was triggered

**Skip when:** you need to *change* behaviour or output before something happens — use the Hooks API (`moodle-hooks-api`). Events are notifications after the fact; observers cannot alter the action or return values.

## File layout

```
<plugin>/
  classes/event/item_created.php     # <target>_<past-tense action>
  classes/observer.php               # observer callbacks
  db/events.php                      # observer registration
  lang/en/<component>.php            # $string['eventitemcreated']
```

Class name must be `<component>\event\<target>_<action>`: the constructor throws `coding_exception` otherwise. `eventname`, `component`, `target` and `action` are derived from the class name — never set them.

## Defining an event

```php
<?php
namespace local_example\event;

/**
 * Item created.
 *
 * @property-read array $other {
 *      - int listid: id of the parent list.
 * }
 */
class item_created extends \core\event\base {

    protected function init() {
        $this->data['crud'] = 'c';                      // c, r, u, d
        $this->data['edulevel'] = self::LEVEL_PARTICIPATING; // or LEVEL_TEACHING, LEVEL_OTHER
        $this->data['objecttable'] = 'local_example_items';  // required if objectid is set
    }

    public static function get_name() {
        return get_string('eventitemcreated', 'local_example');
    }

    public function get_description() {
        // Non-localised, English only. Must not use $this->context (see testing).
        return "The user with id '$this->userid' created the item with id '$this->objectid' " .
            "in the list with id '{$this->other['listid']}'.";
    }

    public function get_url() {
        return new \moodle_url('/local/example/view.php', ['id' => $this->objectid]);
    }

    protected function validate_data() {
        parent::validate_data();
        if (!isset($this->other['listid'])) {
            throw new \coding_exception('The \'listid\' value must be set in other.');
        }
        if ($this->contextlevel != CONTEXT_COURSE) {
            throw new \coding_exception('Context level must be CONTEXT_COURSE.');
        }
    }

    public static function get_objectid_mapping() {
        return ['db' => 'local_example_items', 'restore' => 'local_example_item'];
    }

    public static function get_other_mapping() {
        return ['listid' => ['db' => 'local_example_lists', 'restore' => 'local_example_list']];
    }
}
```

Rules:

- `crud` and `edulevel` are mandatory; `trigger()` throws without them. `edulevel` is a single `LEVEL_*` constant, never a bitmask.
- `LEVEL_TEACHING` = teacher actions affecting learning; `LEVEL_PARTICIPATING` = student learning actions; `LEVEL_OTHER` = everything else (admin, config, views of lists). Participation reports filter on this.
- `other` must be JSON-encodable scalars/arrays — no objects. Document keys in the `@property-read` docblock.
- Do not override `get_name()` without a lang string; the default is an untranslated class-name fallback.
- `get_objectid_mapping()` / `get_other_mapping()` let course log restore remap ids. Unmappable ids: return `\core\event\base::NOT_MAPPED`. Nothing to map in `other`: `return false;`. Missing methods trigger developer debugging during restore.

Lang strings (`lang/en/local_example.php`), convention `event<classname without underscores>`:

```php
$string['eventitemcreated'] = 'Item created';
```

## Standard activity events

Every `mod_*` must provide two events extending core abstracts:

```php
namespace mod_example\event;

class course_module_viewed extends \core\event\course_module_viewed {
    protected function init() {
        $this->data['crud'] = 'r';
        $this->data['edulevel'] = self::LEVEL_PARTICIPATING;
        $this->data['objecttable'] = 'example';           // module instance table
    }

    public static function get_objectid_mapping() {
        return ['db' => 'example', 'restore' => 'example'];
    }
}

class course_module_instance_list_viewed extends \core\event\course_module_instance_list_viewed {
    // Nothing to add: parent sets crud 'r', LEVEL_OTHER, requires CONTEXT_COURSE.
}
```

Parent `course_module_viewed` already provides `get_name()`, `get_description()`, `get_url()` (`/mod/<objecttable>/view.php`) and validates `objectid` + `CONTEXT_MODULE`. Each class goes in its own file.

## Triggering

```php
// view.php
$event = \mod_example\event\course_module_viewed::create([
    'objectid' => $example->id,
    'context'  => $modulecontext,
]);
$event->add_record_snapshot('course', $course);
$event->add_record_snapshot('example', $example);
$event->trigger();

// index.php
$event = \mod_example\event\course_module_instance_list_viewed::create([
    'context' => context_course::instance($course->id),
]);
$event->add_record_snapshot('course', $course);
$event->trigger();
```

`create()` keys: `context` (or `contextid`; required unless fixed in `init()`), `objectid`, `relateduserid`, `other`, `userid` (defaults to `$USER->id`), `courseid` (derived from context — leave it), `anonymous`. Setting `crud`/`edulevel`/`objecttable` here is ignored with a debugging notice.

- Trigger **after** the DB write succeeds, never before.
- `add_record_snapshot($table, $record)` caches full records for observers (`$event->get_record_snapshot()`). Mandatory for deleted records — observers cannot fetch them afterwards. Must be called before `trigger()`; record must contain all table columns.
- An event instance triggers once; a second `trigger()` throws.

## Observers

`db/events.php` (bump `version.php` and purge caches after edits — observers are cached):

```php
<?php
defined('MOODLE_INTERNAL') || die();

$observers = [
    [
        'eventname' => '\core\event\course_deleted',
        'callback'  => '\local_example\observer::course_deleted',
    ],
    [
        'eventname' => '\mod_forum\event\discussion_created',
        'callback'  => '\local_example\observer::discussion_created',
        'internal'  => false,   // run after the DB transaction commits
        'priority'  => 200,     // higher runs first; default 0
    ],
];
```

| Key | Default | Meaning |
|---|---|---|
| `eventname` | — | FQCN with leading `\`. A parent class (e.g. `\core\event\course_module_viewed`) matches all subclasses; `'*'` matches every event. |
| `callback` | — | Static callable receiving the event |
| `internal` | `true` | `true`: run immediately, even inside a transaction. `false`: buffered until the outermost transaction commits; dropped on rollback |
| `priority` | `0` | Higher runs earlier |
| `includefile` | none | Legacy; prefer autoloaded classes |

`classes/observer.php`:

```php
namespace local_example;

class observer {
    public static function course_deleted(\core\event\course_deleted $event): void {
        global $DB;
        $DB->delete_records('local_example_items', ['courseid' => $event->objectid]);
    }

    public static function discussion_created(\mod_forum\event\discussion_created $event): void {
        $task = new \local_example\task\notify_discussion();
        $task->set_custom_data(['discussionid' => $event->objectid, 'contextid' => $event->contextid]);
        $task->set_userid($event->userid);
        \core\task\manager::queue_adhoc_task($task, true);
    }
}
```

Observer rules:

- **Be fast.** Observers run inline in the user's request. Queue an ad-hoc task for email, HTTP calls, recalculation or anything looping over users.
- Use `internal => false` when the observer touches external systems, so rolled-back data is never acted on.
- Read data from the event (`objectid`, `relateduserid`, `other`, `get_record_snapshot()`), not from globals like `$USER` or `$PAGE` — events can be triggered from CLI, cron and web services.
- Exceptions thrown by observers are caught by the manager and reported only via `debugging()` — failures are silent in production. Handle errors yourself.

## Reading logs

```php
$manager = get_log_manager();
$readers = $manager->get_readers('\core\log\sql_reader');
$reader = reset($readers);                    // keyed by plugin, e.g. 'logstore_standard'
if (!$reader) {
    return [];                                // no enabled reader — always handle
}
$select = 'courseid = :courseid AND eventname = :eventname AND timecreated > :since';
$params = [
    'courseid'  => $course->id,
    'eventname' => '\mod_example\event\course_module_viewed',  // stored with leading \
    'since'     => time() - DAYSECS,
];
$count  = $reader->get_events_select_count($select, $params);
$events = $reader->get_events_select($select, $params, 'timecreated DESC', 0, 50);
```

- `get_events_select_iterator()` returns a Traversable wrapping a recordset — close it / iterate fully for large result sets.
- Returned objects are restored events: `get_record_snapshot()` and `trigger()` throw on them; `get_context()` returns false if the context was deleted.
- Need raw SQL joins? Check `$reader instanceof \core\log\sql_internal_table_reader` and use `$reader->get_internal_log_table_name()` (`logstore_standard_log`). Never hardcode the table.
- `logstore_standard` skips events from guests and not-logged-in users unless `logstore_standard/logguests` is on; `loglifetime` purges old rows; `buffersize` batches inserts.

## Privacy

- Logged events contain `userid`, `relateduserid`, IP and `other` — all personal data. Logstores (`logstore_standard`, `logstore_database`) export/delete it through their own privacy providers (`\tool_log\local\privacy\logstore_provider`), so your plugin does not re-export log rows.
- Keep `other` minimal: ids, not names, emails or free text. Anything in `other` lands in the log forever (until `loglifetime`).
- Set `'anonymous' => 1` in `create()` for actions that must not be attributable in reports (e.g. anonymous feedback submission).
- Data your *observer* stores in its own tables must be declared in your plugin's privacy provider (see `moodle-privacy-gdpr`).

## Testing

```php
namespace local_example;

/**
 * @covers \local_example\event\item_created
 */
final class events_test extends \advanced_testcase {

    public function test_item_created(): void {
        $this->resetAfterTest();
        $course = $this->getDataGenerator()->create_course();
        $context = \context_course::instance($course->id);

        $sink = $this->redirectEvents();
        \local_example\api::create_item($course->id, 'Foo');   // code under test
        $events = $sink->get_events();
        $sink->close();

        $this->assertCount(1, $events);
        $event = reset($events);
        $this->assertInstanceOf(\local_example\event\item_created::class, $event);
        $this->assertEquals($context, $event->get_context());
        $this->assertEquals('c', $event->crud);
        $this->assertNotEmpty($event->get_name());
        $this->assertEventContextNotUsed($event);
        $this->assertDebuggingNotCalled();
    }
}
```

- While a sink is open, events are captured and **observers do not run**. To test an observer, trigger the event without a sink (or after `$sink->close()`) and assert its side effects.
- Sink API: `get_events()`, `count()`, `clear()`, `close()`. Filter by class when the action fires several events.
- `assertEventContextNotUsed()` verifies `get_url()`/`get_description()` work on restored events without a context.
- Observer heavy work queued as ad-hoc task: assert with `\core\task\manager::get_adhoc_tasks(task\notify_discussion::class)`, then run it via `$this->runAdhocTasks()`.

## Moodle version notes

| Moodle | Change |
|---|---|
| 4.5 LTS → 5.3 LTS | `\core\event\base`, `db/events.php`, sinks and `sql_reader` unchanged — events written for 4.5 work on 5.3 |
| 5.0 | Deprecated `\core\event\course_module_instances_list_viewed` (plural) removed (MDL-84593) |
| 5.1 | Core moved under `public/` (`public/lib/classes/event/base.php`). `mod_book/folder/imscp/page/resource/url` `course_module_instance_list_viewed` deprecated → `\core\event\course_resources_list_viewed` (MDL-84632). `core_badges_observer` → `\core_badges\event\observer` |
| 5.2 | `\core\event\content_viewed` removed (MDL-87427). `report_eventlist_list_generator::get_core_events_list()` / `get_non_core_event_list()` removed (MDL-87425) |
| 5.3 | `\mod_assign\event\marker_updated` no longer triggered — observe `marker_added` / `marker_removed` |

Override `public static function is_deprecated()` to return `true` when retiring an event; it is hidden from UI such as Event monitor. Check `UPGRADING.md` of each component you observe before an upgrade.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Event class outside `<component>\event\` or without `_` in name | `classes/event/<target>_<action>.php` |
| Missing `crud`/`edulevel` in `init()` | Set both; `trigger()` throws otherwise |
| `objectid` set without `objecttable` | Set `objecttable` in `init()` |
| Passing `crud`/`edulevel`/`courseid` to `create()` | Set static data in `init()`; let `courseid` derive from context |
| Objects or huge payloads in `other` | Ids and scalars only; must JSON-encode |
| Triggering before the DB write / before transaction commit logic | Trigger after the record exists |
| Deleted-record event without `add_record_snapshot()` | Snapshot the record before deletion, before `trigger()` |
| `get_description()` / `get_url()` using `$this->context` or `get_string()` | Use event properties only; English description |
| Emails / HTTP calls inside an observer | Queue an ad-hoc task |
| External side effects with `internal => true` | `internal => false` so rollbacks don't leak |
| Using `$USER`/`$PAGE` in observer | Use `$event->userid`, `$event->get_context()` |
| Hardcoding `logstore_standard_log` | `get_log_manager()->get_readers('\core\log\sql_reader')` |
| Using an event to modify core behaviour | Use a hook (`moodle-hooks-api`) |
| Missing `get_objectid_mapping()` / `get_other_mapping()` | Implement both, or return `NOT_MAPPED` / `false` |
| Observer test with sink open | Close the sink; sinks suppress observers |

## References

- Events API (legacy wiki): https://docs.moodle.org/dev/Events_API
- Logstore plugins: https://moodledev.io/docs/5.3/apis/plugintypes/logstore
- Base class: https://github.com/moodle/moodle/blob/v5.3.0/public/lib/classes/event/base.php
- Event manager: https://github.com/moodle/moodle/blob/v5.3.0/public/lib/classes/event/manager.php
- Log reader interface: https://github.com/moodle/moodle/blob/v5.3.0/public/lib/classes/log/sql_reader.php
- Site admin > Reports > Events list (`report_eventlist`) — browse all events and observers
- Related skills: `moodle-hooks-api`, `moodle-privacy-gdpr`, `moodle-phpunit-testing`


---

### moodle-forms

> Use when building or debugging Moodle forms — moodleform subclasses, definition()/validation(), set_data/get_data/is_cancelled, setType PARAM_ cleaning, addRule, editor/filemanager with file_prepare_standard_editor, autocomplete, date selectors, repeat_elements, hideIf/disabledIf, dynamic_form with core_form/modalform or core_form/dynamicform, mod_form.php (moodleform_mod), and testing forms with mock_submit or Behat.

# Moodle Forms

## Overview

All Moodle forms extend `moodleform` (`lib/formslib.php`, a wrapper over PEAR HTML_QuickForm). You declare elements in `definition()`, validate in `validation()`, and drive the page with `is_cancelled()` → `get_data()` → `display()`. `moodleform` adds and checks `sesskey` automatically. It cleans every submitted value with the `PARAM_*` type you give in `setType()`. `\core_form\dynamic_form` lets the same form load and submit over AJAX, in a modal or inline.

## When to Use

- Adding a settings/edit page to a plugin (`classes/form/*.php`)
- Rich text (`editor`) or attachments (`filemanager`) stored via the File API
- Modal or inline AJAX forms without a page reload
- Activity add/update form (`mod/<modname>/mod_form.php`)
- Debugging "Did you remember to call setType()" notices, lost files, or `invalidsesskey`

**Skip when:** writing admin settings (`settings.php` / `admin_setting_*`). Those use the admin settings API, not `moodleform`.

## Basic form

`classes/form/item_form.php`:

```php
<?php
namespace local_example\form;

defined('MOODLE_INTERNAL') || die();
require_once($CFG->libdir . '/formslib.php');

class item_form extends \moodleform {
    protected function definition(): void {
        $mform = $this->_form;                          // Note the underscore.

        $mform->addElement('hidden', 'id');
        $mform->setType('id', PARAM_INT);

        $mform->addElement('text', 'name', get_string('name'), ['size' => 48]);
        $mform->setType('name', PARAM_TEXT);
        $mform->addRule('name', null, 'required', null, 'client');
        $mform->addRule('name', get_string('maximumchars', '', 255), 'maxlength', 255, 'client');

        $mform->addElement('advcheckbox', 'enabled', get_string('enable'));
        $mform->addElement('select', 'mode', get_string('mode', 'local_example'), ['a' => 'A', 'b' => 'B']);
        $mform->addElement('text', 'limit', get_string('limit', 'local_example'));
        $mform->setType('limit', PARAM_INT);
        $mform->hideIf('limit', 'mode', 'neq', 'b');      // Shown only when mode == 'b'.
        $mform->disabledIf('mode', 'enabled');            // Default condition: 'notchecked'.

        // 'date_selector' takes the same options (startyear, stopyear, timezone, step, optional).
        $mform->addElement('date_time_selector', 'timedue', get_string('duedate', 'local_example'), ['optional' => true]);

        $mform->addElement('autocomplete', 'tags', get_string('tags'), $this->_customdata['tagoptions'],
            ['multiple' => true, 'tags' => true, 'noselectionstring' => get_string('none')]);

        $this->add_action_buttons();                      // On $this, NOT on $mform.
    }

    public function validation($data, $files): array {
        $errors = parent::validation($data, $files);
        if (!empty($data['timedue']) && $data['timedue'] < time()) {
            $errors['timedue'] = get_string('errorpastdate', 'local_example');
        }
        return $errors;                                   // Keyed by element name.
    }
}
```

Constructor: `($action = null, $customdata = null, $method = 'post', $target = '', $attributes = null, $editable = true, $ajaxformdata = null)`. Read `$customdata` as `$this->_customdata`.

## Page controller

```php
require_login($course);
$context = context_course::instance($course->id);
require_capability('local/example:manage', $context);   // moodleform does NOT check capabilities.

$form = new \local_example\form\item_form($PAGE->url, ['context' => $context, 'tagoptions' => $opts]);

if ($form->is_cancelled()) {                              // Call before get_data().
    redirect($returnurl);
} else if ($data = $form->get_data()) {                   // Submitted, sesskey OK, validated, cleaned.
    \local_example\api::save_item($data);
    redirect($returnurl, get_string('changessaved'));
}

$form->set_data($existingrecord);                         // Defaults for first display.
echo $OUTPUT->header();
$form->display();                                         // or $html = $form->render();
echo $OUTPUT->footer();
```

Also: `is_submitted()`, `is_validated()`, `get_submitted_data()` (unvalidated), `no_submit_button_pressed()`, `definition_after_data()` (override to adjust elements after data is loaded), `add_sticky_action_buttons()` (4.3+).

## Types, rules, dependencies

- `text`, `hidden`, `url` without `setType()` trigger "Did you remember to call setType()" and fall back to `PARAM_RAW`. Set types on `textarea`/`editor`/tag autocompletes too. `setTypes([...])` for bulk.
- `addRule($element, $message, $type, $format = null, $validation = 'server')`. Rule types: `required`, `maxlength`, `minlength`, `rangelength`, `email`, `regex`, `lettersonly`, `alphanumeric`, `numeric`, `nopunctuation`, `nonzero`, `positiveint`, `callback`, `compare`. `null` message → default `err_<type>` string from `form`.
- `'client'` rules also run server-side. Client validation is a UX nicety, never the security boundary.
- `hideIf($el, $dependenton, $condition = 'notchecked', $value = '1')` and `disabledIf(...)` conditions: `checked`, `notchecked`, `noitemselected`, `eq`, `neq`, `in`. For `in`, or a multi-select, pass `$value` as an array or a `'a|b'` string. Both are client-side only; a crafted request can still post any value, so re-check in `validation()` if it matters.
- Disabled fields are not posted; `get_data()` falls back to the `set_data()`/`setDefault()` value. Use `advcheckbox` (always posts 0/1), not `checkbox`, when an unticked value must be present.

## Editor and filemanager (File API)

Naming: DB field `description` → element `description_editor`; `attachments` → `attachments_filemanager`.
```php
// definition()
$editoropts = ['maxfiles' => EDITOR_UNLIMITED_FILES, 'maxbytes' => $CFG->maxbytes,
    'trusttext' => false, 'context' => $context, 'subdirs' => false];
$fileopts = ['maxfiles' => 5, 'maxbytes' => $CFG->maxbytes, 'subdirs' => 0, 'accepted_types' => ['.pdf', 'image']];
$mform->addElement('editor', 'description_editor', get_string('description'), null, $editoropts);
$mform->setType('description_editor', PARAM_RAW);
$mform->addElement('filemanager', 'attachments_filemanager', get_string('attachments', 'local_example'),
    null, $fileopts);

// Before display: copy stored files into draft areas.
// $record needs ->description and ->descriptionformat. For a new record use $itemid = null.
$record = file_prepare_standard_editor($record, 'description', $editoropts, $context,
    'local_example', 'description', $record->id ?? null);
$record = file_prepare_standard_filemanager($record, 'attachments', $fileopts, $context,
    'local_example', 'attachments', $record->id ?? null);
$form->set_data($record);

// After get_data(): the item must exist first, so insert, then save files, then update.
if (empty($data->id)) {
    $data->description = '';
    $data->descriptionformat = FORMAT_HTML;
    $data->id = $DB->insert_record('local_example_items', $data);
}
$data = file_postupdate_standard_editor($data, 'description', $editoropts, $context,
    'local_example', 'description', $data->id);       // Sets description, descriptionformat, descriptiontrust.
$data = file_postupdate_standard_filemanager($data, 'attachments', $fileopts, $context,
    'local_example', 'attachments', $data->id);
$DB->update_record('local_example_items', $data);
```
Serve the files via `<plugin>_pluginfile()` in `lib.php`. When displaying, run `file_rewrite_pluginfile_urls()` before `format_text()`.

## repeat_elements

```php
$repeatarray = [
    $mform->createElement('text', 'option', get_string('optionno', 'local_example')),  // '{no}' in label → index+1.
];
$repeatoptions = ['option' => ['type' => PARAM_TEXT, 'helpbutton' => ['option', 'local_example']]];
$count = $this->_customdata['optioncount'] ?? 3;
$this->repeat_elements($repeatarray, $count, $repeatoptions, 'option_repeats', 'option_add_fields',
    3, get_string('addmoreoptions', 'local_example'), true);
```

Submitted values arrive as arrays: `$data->option[0]`, `$data->option[1]`, and so on. Option keys are `default`, `type`, `helpbutton`, `disabledif`, `hideif`, `rule`, `expanded`, `advanced`.

## Dynamic (AJAX / modal) forms

`classes/form/item_modal.php` (constructor is `final`; data comes from JS `args`):

```php
<?php
namespace local_example\form;

class item_modal extends \core_form\dynamic_form {
    protected function definition(): void {
        $mform = $this->_form;
        $mform->addElement('hidden', 'id');
        $mform->setType('id', PARAM_INT);
        $mform->addElement('text', 'name', get_string('name'));
        $mform->setType('name', PARAM_TEXT);
        $mform->addRule('name', null, 'required', null, 'client');
    }

    protected function get_context_for_dynamic_submission(): \context {
        $item = \local_example\api::get_item($this->optional_param('id', 0, PARAM_INT));
        return \context_course::instance($item->courseid);
    }

    protected function check_access_for_dynamic_submission(): void {
        require_capability('local/example:manage', $this->get_context_for_dynamic_submission());
    }

    public function set_data_for_dynamic_submission(): void {
        $this->set_data(\local_example\api::get_item($this->optional_param('id', 0, PARAM_INT)));
    }

    public function process_dynamic_submission() {
        $data = $this->get_data();
        \local_example\api::update_item($data);
        return ['id' => $data->id, 'name' => $data->name];   // JSON-encoded, sent to JS as e.detail.
    }

    protected function get_page_url_for_dynamic_submission(): \moodle_url {
        return new \moodle_url('/local/example/view.php', ['id' => $this->optional_param('id', 0, PARAM_INT)]);
    }
}
```

The `core_form_dynamic_form` web service builds the form with `$isajaxsubmission = true`. Before `definition()` runs, it calls `validate_context()`, then `$PAGE->set_url()`, then `check_access_for_dynamic_submission()`.

```javascript
import ModalForm from 'core_form/modalform';
import DynamicForm from 'core_form/dynamicform';

const modal = new ModalForm({
    formClass: 'local_example\\form\\item_modal',
    args: {id: 42},
    modalConfig: {title: 'Edit item'},
    returnFocus: e.target,
});
modal.addEventListener(modal.events.FORM_SUBMITTED, (e) => window.console.log(e.detail));
modal.show();
// Inline variant: renders into a container instead of a modal.
const inline = new DynamicForm(document.querySelector('#item-form'), 'local_example\\form\\item_modal');
inline.addEventListener(inline.events.FORM_SUBMITTED, (e) => { e.preventDefault(); inline.load({id: 42}); });
inline.load({id: 42});
```

Events on both classes: `FORM_SUBMITTED`, `FORM_CANCELLED`, `CLIENT_VALIDATION_ERROR`, `SERVER_VALIDATION_ERROR`, `ERROR`, `SUBMIT_BUTTON_PRESSED`, `NOSUBMIT_BUTTON_PRESSED`, `CANCEL_BUTTON_PRESSED`. `ModalForm` also has `LOADED`.

## Activity form (mod_form.php)

```php
<?php
defined('MOODLE_INTERNAL') || die();
require_once($CFG->dirroot . '/course/moodleform_mod.php');

class mod_example_mod_form extends moodleform_mod {
    public function definition() {
        $mform = $this->_form;
        $mform->addElement('header', 'general', get_string('general', 'form'));
        $mform->addElement('text', 'name', get_string('name'), ['size' => 48]);
        $mform->setType('name', PARAM_TEXT);
        $mform->addRule('name', null, 'required', null, 'client');
        $this->standard_intro_elements();              // introeditor (+ showdescription).
        $this->standard_coursemodule_elements();       // Visibility, groups, availability, completion, tags...
        $this->add_action_buttons();                   // Adds "Save and return" + "Save and display".
    }

    public function data_preprocessing(&$defaultvalues) {
        // Array by reference: unpack DB values into form fields (draft areas, serialized options).
    }

    public function data_postprocessing($data) {
        // Adjust get_data() output (e.g. unset unchecked completion rules).
    }
}
```

The class name must be `mod_<modname>_mod_form`, in `mod/<modname>/mod_form.php` or `classes/mod_form.php`. Persist in `<modname>_add_instance($data, $mform)` and `<modname>_update_instance()` in `lib.php`. For custom completion rules, override `add_completion_rules()` (return element names) and `completion_rule_enabled($data)`. Use `$this->context`, `$this->current`, `$this->get_course()`.

## Security

- `sesskey` is added as a hidden field and checked by `moodleform` whenever `_qf__<formclass>` is submitted. Do not add your own.
- A form is not an access check. Call `require_login()` and `require_capability()` on the page, or in `check_access_for_dynamic_submission()` for dynamic forms.
- Hidden fields such as `id` are user-controlled. Re-load the record and re-check that it belongs to the validated context.
- `PARAM_RAW` on editor output is fine *only* because you `format_text()` it on output. Never echo it raw.

## Testing

PHPUnit (`mock_submit` sets `$_POST`, the `_qf__` marker, and `sesskey`):

```php
// Classic form: mock BEFORE constructing.
item_form::mock_submit(['name' => 'Foo', 'mode' => 'a', 'enabled' => 1]);
$form = new item_form(null, ['context' => \context_system::instance(), 'tagoptions' => []]);
$this->assertEquals('Foo', $form->get_data()->name);

// Dynamic form: mirrors what the core_form_dynamic_form web service does.
$formdata = item_modal::mock_ajax_submit(['id' => $item->id, 'name' => 'New']);
$form = new item_modal(null, null, 'post', '', [], true, $formdata, true);
$form->set_data_for_dynamic_submission();
$this->assertTrue($form->is_validated());
$result = $form->process_dynamic_submission();
```

Behat:

```gherkin
And I set the following fields to these values:
  | Name | Foo |
  | Mode | B   |
And I press "Save changes"
# Modal form:
And I click on "Save changes" "button" in the "Edit item" "dialogue"
```

## Moodle version notes

| Moodle | Change (core_form `UPGRADING.md`) |
|--------|-----------------------------------|
| 4.5 LTS | `duration` rejects negative values unless the `allownegative` option is `true` (MDL-82687) |
| 5.0    | `cohort` element accepts an `includes` option (`self`, `parents`, `all`) (MDL-83641) |
| 5.1+   | Code moved under `public/`: `public/lib/formslib.php`, `public/lib/form/` |
| 5.2    | Removed `\core_form\filetypes_util::is_whitelisted()` / `get_not_whitelisted()` (MDL-87426) |
| 5.3 LTS | `duration` throws an exception if `defaultunit` is not in the `units` option (MDL-89434) |

Core form APIs (`moodleform`, `dynamic_form`, `moodleform_mod`, file helpers) keep the same signatures from 4.5 to 5.3. Check `public/lib/form/UPGRADING.md` before relying on element options.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Missing `setType()` | Every text/hidden/editor field needs a `PARAM_*` type |
| `$mform->add_action_buttons()` | It is `$this->add_action_buttons()` (moodleform method) |
| Calling `get_data()` before `is_cancelled()` | Check cancel first, then redirect |
| Relying on the form for permissions | `require_capability()` on the page or in `check_access_for_dynamic_submission()` |
| Editor named `description` | Name it `description_editor`. Use `file_prepare_`/`file_postupdate_standard_editor` |
| `file_postupdate_*` before the record exists | Insert first to get `$itemid`, save files, then update |
| Files vanish on edit | Call `file_prepare_standard_*` before `set_data()` |
| hideIf'd field assumed absent | It is still submitted. Validate server-side |
| Overriding the `dynamic_form` constructor | It is `final`. Read args via `$this->optional_param()` |
| PHPUnit `get_data()` returns null | Call `mock_submit()` *before* constructing the form; include required fields |

## References

- Forms API: https://moodledev.io/docs/apis/subsystems/form
- Form usage / mod_form: https://moodledev.io/docs/apis/subsystems/form/usage
- Files in forms: https://moodledev.io/docs/apis/subsystems/form/usage/files
- Modal and AJAX forms: https://docs.moodle.org/dev/Modal_and_AJAX_forms
- Source: `public/lib/formslib.php`, `public/lib/form/classes/dynamic_form.php`, `public/course/moodleform_mod.php`, `public/lib/form/amd/src/{modalform,dynamicform}.js`
- Upgrade notes: `public/lib/form/UPGRADING.md`


---

### moodle-hooks-api

> Use when implementing or migrating to the Moodle 4.4+ Hooks API. Covers hook class authoring (db/hooks.php), callback registration, dispatching, replacing legacy magic callbacks (extend_navigation, before_http_headers, etc.), and testing hook listeners.

# Moodle Hooks API

## Overview

Moodle 4.4 introduced a typed Hooks API (`core\hook\manager`) replacing the unmaintainable jungle of magic callback functions like `<plugin>_extend_navigation`, `<plugin>_before_http_headers`, `<plugin>_extend_settings_navigation`, etc. Hooks are real classes with typed payloads, dispatched through `\core\di::get(\core\hook\manager::class)`. Plugins register interest via `db/hooks.php`.

## When to Use

- Adding cross-cutting behavior triggered by core (navigation, page output, user login, course events) without monkey-patching
- Migrating a plugin off legacy magic callbacks (deprecated 4.4+, will be removed)
- Authoring a hook *class* in core or in a plugin that other plugins can listen to
- Writing tests for hook listeners

**Skip when:** the event you care about is a `\core\event\*` (Events 2 API — different system, used for audit/logging). Hooks are for *modifying* behavior; Events are for *reacting to* facts.

## Core concepts

| Concept | Where it lives | Purpose |
|---|---|---|
| Hook class | `classes/hook/<name>.php` | Typed payload, optional setters for listeners to mutate |
| Listener registration | `db/hooks.php` | Maps hook class -> callback (`Class::method`) + priority |
| Dispatcher call | Core or plugin code | `\core\di::get(\core\hook\manager::class)->dispatch(new \plugin\hook\thing(...));` |
| Listener method | Any class | Static or instance method taking the hook instance |

## Listening to a core hook

`db/hooks.php`:

```php
<?php
defined('MOODLE_INTERNAL') || die();

$callbacks = [
    [
        'hook'     => \core\hook\output\before_standard_top_of_body_html_generation::class,
        'callback' => \local_example\hook_listener::class . '::inject_banner',
        'priority' => 100, // higher runs first
    ],
];
```

`classes/hook_listener.php`:

```php
<?php
namespace local_example;

use core\hook\output\before_standard_top_of_body_html_generation as hook;

class hook_listener {
    public static function inject_banner(hook $hook): void {
        global $USER;
        if (isguestuser() || !isloggedin()) {
            return;
        }
        $hook->add_html('<div class="alert alert-info">Hello, ' . s($USER->firstname) . '</div>');
    }
}
```

After adding or changing `db/hooks.php`, purge caches: `php admin/cli/purge_caches.php`.

## Authoring your own hook

`classes/hook/before_widget_render.php`:

```php
<?php
namespace local_example\hook;

use core\hook\described_hook_interface;
use core\hook\stoppable_event_interface;

class before_widget_render implements described_hook_interface, stoppable_event_interface {
    private bool $stopped = false;
    private string $html = '';

    public function __construct(public readonly int $widgetid, public readonly \context $context) {}

    public static function get_hook_description(): string {
        return 'Dispatched before a widget renders. Listeners may append HTML or veto rendering.';
    }

    public static function get_hook_tags(): array {
        return ['output', 'widget'];
    }

    public function add_html(string $html): void { $this->html .= $html; }
    public function get_html(): string { return $this->html; }

    public function stop(): void { $this->stopped = true; }
    public function isPropagationStopped(): bool { return $this->stopped; }
}
```

Dispatch:

```php
$hook = new \local_example\hook\before_widget_render($widgetid, $context);
\core\di::get(\core\hook\manager::class)->dispatch($hook);
if ($hook->isPropagationStopped()) {
    return ''; // veto
}
echo $hook->get_html();
```

## Migrating magic callbacks

| Legacy callback | Replacement hook |
|---|---|
| `<plugin>_extend_navigation` (global nav) | still a lib.php callback; for the **primary** (top) nav use `\core\hook\navigation\primary_extend` |
| `<plugin>_extend_navigation_primary` | **not a callback**: Moodle never calls it (5.3 `primary.php` only dispatches `\core\hook\navigation\primary_extend`). Always use the hook. |
| `<plugin>_before_http_headers` | `\core\hook\output\before_http_headers` |
| `<plugin>_before_standard_top_of_body_html` | `\core\hook\output\before_standard_top_of_body_html_generation` |
| `<plugin>_before_footer` | `\core\hook\output\before_footer_html_generation` |
| `<plugin>_after_config` | `\core\hook\after_config` |
| `<plugin>_extend_settings_navigation` | check `\core\hook\navigation\*` for current name |

Migration steps:

1. Search for legacy callbacks: `grep -rn "function.*_extend_navigation\|_before_http_headers\|_after_config" .`
2. For each, find the matching hook class in `lib/classes/hook/` of your Moodle install.
3. Create `db/hooks.php` mapping; move the callback body into a listener class.
4. Delete the legacy function from `lib.php`.
5. Bump `version.php`, purge caches, run tests.

## Testing hook listeners

```php
<?php
namespace local_example;

defined('MOODLE_INTERNAL') || die();

final class hook_listener_test extends \advanced_testcase {
    /** @covers \local_example\hook_listener::inject_banner */
    public function test_banner_injected_for_logged_in_user(): void {
        $this->resetAfterTest();
        $this->setUser($this->getDataGenerator()->create_user());

        $hook = new \core\hook\output\before_standard_top_of_body_html_generation();
        \core\di::get(\core\hook\manager::class)->dispatch($hook);

        $this->assertStringContainsString('Hello,', $hook->get_output());
    }

    public function test_skipped_for_guest(): void {
        $this->resetAfterTest();
        $this->setGuestUser();

        $hook = new \core\hook\output\before_standard_top_of_body_html_generation();
        \core\di::get(\core\hook\manager::class)->dispatch($hook);

        $this->assertStringNotContainsString('Hello,', $hook->get_output());
    }
}
```

## CLI: list registered hooks

```bash
php admin/cli/hooks_list.php          # all hooks + listeners
php admin/cli/hooks_list.php --hook=core\\hook\\output\\before_http_headers
```

## Gotchas

- **Purge caches** after any `db/hooks.php` change. Listener registration is cached.
- **Priority** is a *hint* — order between equal priorities is undefined. Don't rely on it for correctness.
- **Stoppable hooks**: only implement `stoppable_event_interface` if vetoing is meaningful. Most output hooks are not stoppable.
- **Don't dispatch hooks from constructors or `setUp()`** — they can have side effects.
- **DI container**: always resolve `manager` via `\core\di::get(...)`. Don't `new` it.
- **Backporting**: pre-4.4 plugins still need legacy callbacks. Either keep both with a version check, or drop pre-4.4 support and bump `requires` in `version.php`.

## Checklist

- [ ] `db/hooks.php` exists with correct `hook` class FQCN
- [ ] Listener class is autoloadable (under `classes/` with PSR-4)
- [ ] Caches purged after edit
- [ ] Tests cover both the action and the no-op branch
- [ ] Legacy callback removed (or version-gated) after migration
- [ ] `version.php` bumped


---

### moodle-mobile-app

> Use when integrating a Moodle plugin with the Moodle Mobile app — db/mobile.php remote templates, Ionic/Angular components delivered server-side, mobile.php view types, addons, push notifications, and offline support.

# Moodle Mobile App Integration

## Overview

Moodle Mobile app (Ionic/Angular) loads plugin UI as **remote templates** declared in `db/mobile.php`. The server returns Mustache-like templates + JS that the app renders inline. No app rebuild required — works on any user's installed app once the site declares the addon.

## When to Use

- Adding plugin UI to mobile app
- Surfacing notifications, dashboard items, or activity views in the app
- Offline-capable content
- Push notifications for plugin events

**Skip when:** plugin only used in browser admin UI.

## Architecture

```
Moodle server                          Moodle Mobile app
─────────────                          ─────────────────
db/mobile.php          ────────────►   Discovers addons via
classes/output/mobile.php              tool_mobile_get_plugins_supporting_mobile

Returns                ────────────►   Renders Ionic components
  templates (.html)
  initial JS
  styles
```

App calls a server function which returns:
- A Mustache-like template (Ionic + custom directives)
- Optional JS to run client-side
- Optional initial data
- Optional offline functions

## db/mobile.php

```php
<?php
defined('MOODLE_INTERNAL') || die();

$addons = [
    'local_example' => [
        'handlers' => [
            'mainmenu' => [
                'displaydata' => [
                    'title' => 'pluginname',
                    'icon'  => 'list',
                    'class' => '',
                ],
                'delegate'    => 'CoreMainMenuDelegate',
                'method'      => 'mobile_main_menu_view',
                'styles'      => [
                    'url'     => '/local/example/mobile/styles.css',
                    'version' => 1,
                ],
                'offlinefunctions' => [
                    'mobile_main_menu_view' => [],
                ],
            ],
            'courseoption' => [
                'displaydata' => [
                    'title' => 'attendance',
                    'class' => '',
                ],
                'delegate' => 'CoreCourseOptionsDelegate',
                'method'   => 'mobile_course_view',
            ],
        ],
        'lang' => [
            ['pluginname', 'local_example'],
            ['attendance', 'local_example'],
        ],
    ],
];
```

### Delegates

| Delegate | Where it shows |
|----------|----------------|
| `CoreMainMenuDelegate` | Main menu (bottom tab bar) |
| `CoreUserDelegate` | User profile page |
| `CoreCourseOptionsDelegate` | Course menu |
| `CoreCourseModuleDelegate` | Activity in course (for `mod_*` plugins) |
| `CoreBlockDelegate` | Sidebar block (for `block_*`) |
| `CoreSettingsDelegate` | App settings page |
| `CoreMessageOutputDelegate` | Message output handler |

## classes/output/mobile.php

```php
<?php
namespace local_example\output;
defined('MOODLE_INTERNAL') || die();

class mobile {

    public static function mobile_main_menu_view(array $args): array {
        global $DB, $USER;

        $items = $DB->get_records('local_example_items',
            ['userid' => $USER->id], 'timecreated DESC', '*', 0, 20);

        return [
            'templates' => [
                [
                    'id'   => 'main',
                    'html' => self::render_main_template(),
                ],
            ],
            'javascript' => self::get_javascript(),
            'otherdata'  => [
                'items' => json_encode(array_values($items)),
                'sesskey' => sesskey(),
            ],
            'files' => [],
        ];
    }

    private static function render_main_template(): string {
        return '
<ion-list>
    <ion-item-divider><ion-label>{{ \'plugin.local_example.attendance\' | translate }}</ion-label></ion-item-divider>
    <ion-item *ngFor="let item of CONTENT_OTHERDATA.items">
        <ion-label>
            <h2>{{ item.name }}</h2>
            <p>{{ item.timecreated | coreFormatDate }}</p>
        </ion-label>
        <ion-button slot="end" (click)="markPresent(item.id)">
            {{ \'plugin.local_example.markpresent\' | translate }}
        </ion-button>
    </ion-item>
</ion-list>';
    }

    private static function get_javascript(): string {
        return "
this.markPresent = (id) => {
    const params = {sessionid: id, userid: this.CoreSitesProvider.getCurrentSite().getUserId()};
    return this.CoreSitesProvider.getCurrentSite()
        .write('local_example_mark_present', params)
        .then((result) => {
            this.CoreDomUtilsProvider.showToast('plugin.local_example.marked', true, 2000);
        });
};";
    }
}
```

## Required web services

The function name in `db/mobile.php` (`'method' => 'mobile_main_menu_view'`) must be exposed as a web service in `db/services.php`:

```php
$functions = [
    'local_example_mobile_main_menu_view' => [
        'classname'    => 'local_example\output\mobile',
        'methodname'   => 'mobile_main_menu_view',
        'description'  => 'Main menu mobile view',
        'type'         => 'read',
        'capabilities' => '',
        'services'     => [MOODLE_OFFICIAL_MOBILE_SERVICE],
    ],
];
```

Plus the AJAX/REST functions used inside the template (`local_example_mark_present`).

## Template syntax

Mobile templates use Angular + Ionic with Moodle directives:

| Directive | Use |
|-----------|-----|
| `{{ 'plugin.local_example.foo' \| translate }}` | Lang string |
| `{{ value \| coreFormatDate }}` | Format unix timestamp |
| `{{ html \| coreFormatText }}` | Format Moodle text |
| `<core-format-text [text]="html" />` | Same, component form |
| `*ngFor="let item of CONTENT_OTHERDATA.items"` | Loop |
| `*ngIf="condition"` | Conditional |
| `(click)="handler()"` | Event |
| `<ion-item>`, `<ion-list>`, `<ion-button>` | Ionic UI |
| `<core-empty-box>` | "Nothing here" placeholder |

`CONTENT_OTHERDATA` = data passed via `'otherdata'`. Strings JSON-decoded automatically.

## JavaScript scope

Helpers injected into JS scope:

| Object | Use |
|--------|-----|
| `this.CoreSitesProvider` | Current site, current user, web service calls |
| `this.CoreDomUtilsProvider` | Toasts, alerts, modals |
| `this.CoreFilepoolProvider` | Cache files for offline |
| `this.CoreUtilsProvider` | Misc helpers |
| `this.refreshContent(false)` | Reload current view |

## Offline support

Add functions to `'offlinefunctions'`:

```php
'offlinefunctions' => [
    'mobile_main_menu_view' => [],
    'local_example_get_items' => [],
],
```

App pre-fetches results during sync — they survive offline. For mutations (mark present), use the offline write API:

```javascript
this.CoreSitesProvider.getCurrentSite().write(
    'local_example_mark_present',
    params,
    {forceOffline: false, getFromCache: false}
).catch((error) => {
    if (this.CoreUtilsProvider.isWebServiceError(error)) {
        return Promise.reject(error);
    }
    // Queue for later sync
    return this.CoreCourseProvider.storeOfflineAction(...);
});
```

## Push notifications

Push delivery via Moodle's airnotifier service. Plugin events trigger notifications via `\core\message\manager::send_message()`. Mobile app receives them automatically when:

- Site has airnotifier configured (Site admin > Mobile > Push notifications)
- User logged into mobile app
- User has the addon's notification preference enabled

## Testing

1. Local dev: install Moodle Mobile app, point at `http://10.0.2.2:8000` (Android emulator) or your LAN IP
2. Site admin > Mobile > Enable web services for mobile devices
3. Log in to app — addon appears
4. To force template re-fetch after server change: pull-to-refresh, or app settings > Synchronisation > Synchronise now
5. Browser-based dev: `npx ionic serve` against [`moodle-mobile-app`](https://github.com/moodlehq/moodleapp) source pointing at your site

## Styles

`local/example/mobile/styles.css` (referenced from `db/mobile.php`):

```css
.local_example-marked {
    color: var(--ion-color-success);
    font-weight: bold;
}
```

Bumping `'version' => N` in `db/mobile.php` invalidates app's cached styles.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Method not exposed as web service | Declare in `db/services.php` with `MOODLE_OFFICIAL_MOBILE_SERVICE` |
| Lang strings not declared in `db/mobile.php` | App can't render `{{ 'plugin...' | translate }}` |
| `<div>` instead of Ionic `<ion-*>` | Use Ionic components for native look |
| Forgetting `MOODLE_OFFICIAL_MOBILE_SERVICE` | Web service callable but not for mobile |
| Heavy DB queries on every refresh | Cache via MUC + invalidate on update |
| Hand-formatting timestamps | Use `coreFormatDate` filter |
| Embedding HTML directly | Use `coreFormatText` for `format_text`-equivalent escaping |
| No `offlinefunctions` for read views | Pre-fetch fails — declare them |
| Not bumping styles `version` | App keeps old CSS |
| Calling `fetch()` directly | Use `CoreSitesProvider` — handles auth + tokens |

## References

- Mobile addons: https://moodledev.io/general/app/development/plugins-development-guide
- Templates spec: https://moodledev.io/general/app/development/plugins-development-guide/templates
- Delegates list: https://moodledev.io/general/app/development/plugins-development-guide/api-reference
- Offline support: https://moodledev.io/general/app/development/plugins-development-guide/offline
- Push notifications: https://moodledev.io/general/app/development/plugins-development-guide/notifications
- App source: https://github.com/moodlehq/moodleapp


---

### moodle-performance

> Use when optimizing Moodle plugin performance — MUC caching definitions, query optimization, recordsets vs records, ad-hoc and scheduled tasks, lazy loading, OPcache, query log analysis, $PERF, and performance debug toolbar.

# Moodle Performance

## Overview

Moodle bottlenecks: too many DB queries per request, full-table scans, loading large recordsets into memory, blocking work on the request path. Mitigations: MUC caching, indexes, recordsets, ad-hoc tasks, careful capability checks.

## When to Use

- Page renders slowly / hits per-page query limits
- N+1 query pattern in loops
- Memory-blow on large datasets
- Long-running operations on POST handlers
- Tuning a custom report or scheduled task

## Diagnosis

### Performance debug

`config.php`:

```php
$CFG->debug = (E_ALL | E_STRICT);
$CFG->debugdisplay = 1;
$CFG->perfdebug = 15;     // shows query count + timings in footer
```

Site admin > Development > Debugging > Performance info: enables the footer toolbar (queries, time, memory, MUC hits/misses, sessions reads/writes).

### `$PERF`

```php
global $PERF;
$start = microtime(true);
// ... work ...
$PERF->dbqueries++;       // your manual counter
mtrace('Took ' . round(microtime(true) - $start, 3) . 's');
```

### Slow query log

Postgres / MySQL slow-query log — turn on in dev. Moodle prefixes queries with the source class via `$CFG->dboptions['debug']`.

## MUC — Moodle Universal Cache

3 cache modes:

| Mode | Storage | Lifetime | Use |
|------|---------|----------|-----|
| `MODE_APPLICATION` | Persistent (file/Redis/Memcached) | Until invalidated | Shared computed values |
| `MODE_SESSION` | Session | Session lifetime | Per-user computed values |
| `MODE_REQUEST` | PHP request | Single request | Memoize within request |

### Define a cache

`db/caches.php`:

```php
<?php
defined('MOODLE_INTERNAL') || die();

$definitions = [
    'active_announcements' => [
        'mode'         => cache_store::MODE_APPLICATION,
        'simplekeys'   => true,
        'simpledata'   => true,
        'ttl'          => 600,
        'invalidationevents' => ['changesin_local_announcements'],
    ],
    'user_dashboard' => [
        'mode'       => cache_store::MODE_SESSION,
        'simplekeys' => true,
    ],
];
```

Bump `version.php` after edits.

### Use the cache

```php
$cache = \cache::make('local_announcements', 'active_announcements');
$value = $cache->get('all');
if ($value === false) {
    $value = $this->compute_announcements();
    $cache->set('all', $value);
}
return $value;
```

### Invalidate

```php
\cache_helper::invalidate_by_event('changesin_local_announcements', ['all']);
// or
$cache->delete('all');
$cache->purge();
```

Trigger invalidation from a settings save or an observer.

### `simplekeys` / `simpledata`

- `simplekeys: true` — keys are alphanum (skips hashing) — faster
- `simpledata: true` — values are scalars/arrays of scalars (skips serialization) — much faster

Use both whenever possible.

### Static cache (per-request)

```php
$cache = \cache::make('local_announcements', 'request_lookup');
// MODE_REQUEST in caches.php — auto-cleared at end of request
```

## DB optimization

### Recordsets for large data

```php
// BAD — loads everything into memory
$rows = $DB->get_records('huge_table');
foreach ($rows as $r) { /* ... */ }

// GOOD — streams
$rs = $DB->get_recordset('huge_table');
foreach ($rs as $r) { /* ... */ }
$rs->close();      // ALWAYS close
```

Use `get_recordset_sql` with `LIMIT` + offset for batched processing of millions of rows.

### Avoid N+1

```php
// BAD
foreach ($courses as $c) {
    $teacher = $DB->get_record('user', ['id' => $c->teacherid]);
}

// GOOD — single query
$tids = array_column($courses, 'teacherid');
[$insql, $params] = $DB->get_in_or_equal($tids);
$teachers = $DB->get_records_sql("SELECT * FROM {user} WHERE id $insql", $params);
```

### Indexes

```xml
<INDEX NAME="userid-courseid" UNIQUE="false" FIELDS="userid, courseid"/>
```

Edit via XMLDB editor. Composite index column order matters — most-selective first, leftmost-prefix usable for partial queries.

### `EXPLAIN` your queries

```bash
mysql> EXPLAIN SELECT ... ;
postgres=# EXPLAIN ANALYZE SELECT ... ;
```

Look for:
- `type: ALL` (full scan) — needs index
- `Using filesort` / `Using temporary` — sort spilling
- High `rows` estimate — selectivity issue

## Move work off the request

### Ad-hoc task — fire-and-forget

```php
// classes/task/send_report.php
namespace local_example\task;
class send_report extends \core\task\adhoc_task {
    public function execute(): void {
        $data = $this->get_custom_data();
        // do work
    }
}

// trigger:
$task = new \local_example\task\send_report();
$task->set_custom_data(['userid' => $user->id, 'reportid' => $r->id]);
$task->set_userid($user->id);     // runs as that user
\core\task\manager::queue_adhoc_task($task);
```

Tasks run via cron. Long jobs don't block HTTP request.

### Scheduled task — recurring

`db/tasks.php`:

```php
$tasks = [[
    'classname' => 'local_example\task\cleanup',
    'blocking'  => 0,
    'minute'    => '0',
    'hour'      => '3',
    'day'       => '*',
    'month'     => '*',
    'dayofweek' => '*',
]];
```

```php
class cleanup extends \core\task\scheduled_task {
    public function get_name(): string {
        return get_string('task:cleanup', 'local_example');
    }
    public function execute(): void {
        // ...
    }
}
```

Run cron: `php admin/cli/cron.php`. Production: cron entry every minute.

### Locks for non-overlapping execution

```php
$locktype = 'local_example_cleanup';
$lockfactory = \core\lock\lock_config::get_lock_factory($locktype);
if (!$lock = $lockfactory->get_lock('main', 5)) {
    return;     // another instance running
}
try {
    // ...
} finally {
    $lock->release();
}
```

## Capability check optimization

`has_capability()` is expensive at scale. For lists:

```php
// BAD — N capability checks
foreach ($users as $u) {
    if (has_capability('mod/quiz:attempt', $context, $u)) { /* ... */ }
}

// GOOD — single batched query
$users = get_users_by_capability($context, 'mod/quiz:attempt', 'u.id, u.firstname, u.lastname');
```

## Output / page

```php
$PAGE->set_pagelayout('embedded');     // skips heavy regions when appropriate
$PAGE->add_body_class('skip-some-blocks');
```

Lazy-load AMD modules:

```javascript
// only load when needed
const onClick = async () => {
    const {init} = await import('local_example/heavy');
    init();
};
```

## OPcache + APCu

`php.ini`:

```ini
opcache.enable = 1
opcache.memory_consumption = 256
opcache.max_accelerated_files = 20000
opcache.validate_timestamps = 0    # production only
opcache.revalidate_freq = 0
```

Moodle benefits massively from OPcache. With `validate_timestamps=0`, restart PHP after deploys.

APCu for Moodle config cache: `$CFG->localcachedir = '/var/cache/moodle';`

## Sessions

- Use Redis sessions in production (`$CFG->session_handler_class = '\core\session\redis'`)
- File sessions don't scale past one app server
- Session writes — see "session lock" issues if multiple AJAX requests block on session

```php
// release session lock early when only reading
\core\session\manager::write_close();
```

## Frontend

- Run `npx grunt amd` — production builds are minified
- Enable browser caching: `$CFG->cachejs = true; $CFG->cachetemplates = true;`
- Theme designer mode (`$CFG->themedesignermode`) — OFF in production (disables CSS cache)

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| `get_records` on huge table | `get_recordset` + close |
| N+1 in loops | Batch with `get_in_or_equal` |
| Sending email on POST | Move to ad-hoc task |
| `has_capability` per row | `get_users_by_capability` |
| MUC without `simplekeys`/`simpledata` | Set both true when possible |
| MUC `MODE_REQUEST` for cross-request data | Use `MODE_APPLICATION` |
| Long lock without try/finally | Release in `finally` block always |
| Theme designer mode on prod | Off — kills CSS caching |
| `validate_timestamps = 1` | OFF in prod, restart on deploy |
| Forgetting `$rs->close()` | Recordset leaks — always close |
| File sessions on multi-app-server | Switch to Redis/Memcached |

## Profiling

`xhprof` / `tideways`:

```php
// quick on-demand profile
$CFG->profilingenabled = true;
$CFG->profilingautostart = false;
// add ?PROFILEME to URL — view in admin/tool/profiling
```

Per-request: `Site admin > Development > Profiling`.

## References

- MUC: https://moodledev.io/docs/apis/subsystems/muc
- Tasks API: https://moodledev.io/docs/apis/core/task
- Performance recommendations: https://docs.moodle.org/en/Performance_recommendations
- DB API recordsets: https://moodledev.io/docs/apis/core/dml#get_recordset
- Profiling: https://moodledev.io/general/development/tools/profiling


---

### moodle-phpunit-testing

> Use when writing, running, or debugging PHPUnit tests for Moodle plugins or core. Covers advanced_testcase, resetAfterTest, data generators, mocking $DB, testing events/tasks/external functions, and CLI invocation.

# Moodle PHPUnit Testing

## Overview

Moodle ships its own PHPUnit harness with test bootstrap, transactional resets, and data generators. Tests live in `<plugin>/tests/<thing>_test.php` and extend `advanced_testcase`. Never call `parent::setUp()` for DB cleanup — use `$this->resetAfterTest()`.

## When to Use

- Writing unit/integration tests for any Moodle plugin or core API
- Debugging test failures (`Database was modified` errors, isolation issues)
- Adding a data generator (`tests/generator/lib.php`)
- Testing events, scheduled tasks, ad-hoc tasks, external functions
- Setting up CI for Moodle test suites

**Skip when:** writing Behat acceptance tests (use `moodle-behat-testing`).

## First-time setup

```bash
php admin/tool/phpunit/cli/init.php       # writes phpunit.xml + initializes test DB
vendor/bin/phpunit --testsuite local_example_testsuite
```

`phpunit.xml` is regenerated by `init.php` — never hand-edit. Re-run after installing a new plugin.

## Test class skeleton

```php
<?php
namespace local_example;
defined('MOODLE_INTERNAL') || die();

/**
 * @group local_example
 * @covers \local_example\manager
 */
final class manager_test extends \advanced_testcase {

    public function test_create_item(): void {
        $this->resetAfterTest();
        $generator = self::getDataGenerator();
        $course = $generator->create_course();
        $user = $generator->create_user();

        $manager = new manager();
        $id = $manager->create_item($course->id, $user->id, 'hello');

        global $DB;
        $row = $DB->get_record('local_example_items', ['id' => $id], '*', MUST_EXIST);
        $this->assertSame('hello', $row->name);
    }
}
```

Key rules:
- File name: `<thing>_test.php`, class: `<thing>_test`
- `final class` (Moodle policy since 4.2)
- `@covers` annotation required by Moodle CS
- `@group <component>` enables `--group` filtering
- `void` return type on test methods, `: void` on `setUp`
- `self::` (not `$this->`) for static methods like `getDataGenerator()`

## Data generators

Plugin generator at `tests/generator/lib.php`:

```php
<?php
defined('MOODLE_INTERNAL') || die();

class local_example_generator extends component_generator_base {
    public function create_item(array $record = []): \stdClass {
        global $DB, $USER;
        $defaults = [
            'courseid'   => 0,
            'userid'     => $USER->id,
            'name'       => 'Item ' . random_string(8),
            'timecreated'=> time(),
        ];
        $record = (object)array_merge($defaults, $record);
        $record->id = $DB->insert_record('local_example_items', $record);
        return $record;
    }
}
```

Use:

```php
$gen = self::getDataGenerator()->get_plugin_generator('local_example');
$item = $gen->create_item(['name' => 'test']);
```

Activity module generator extends `testing_module_generator` and implements `create_instance()`.

## Common patterns

### Test an event

```php
$sink = $this->redirectEvents();
$manager->do_thing();
$events = $sink->get_events();
$sink->close();
$this->assertCount(1, $events);
$this->assertInstanceOf(\local_example\event\thing_done::class, $events[0]);
```

### Test an email

```php
$sink = $this->redirectEmails();
$manager->notify($user);
$messages = $sink->get_messages();
$this->assertSame($user->email, $messages[0]->to);
```

### Test a scheduled task

```php
$task = new \local_example\task\cleanup();
$task->execute();
// assert side effects
```

### Test an external (web service) function

```php
$this->setUser($user);
$result = \local_example\external\get_items::execute($courseid);
$result = \core_external\external_api::clean_returnvalue(
    \local_example\external\get_items::execute_returns(),
    $result
);
$this->assertCount(2, $result);
```

`clean_returnvalue` is mandatory — catches schema mismatches.

### Test an ad-hoc task

```php
\core\task\manager::queue_adhoc_task(new \local_example\task\send_report());
$this->runAdhocTasks(\local_example\task\send_report::class);
```

### Login as a user

```php
$user = $this->getDataGenerator()->create_user();
$this->setUser($user);             // sets $USER global
$this->setAdminUser();             // shortcut
$this->setGuestUser();
```

### Time-travel

```php
$this->mock_clock_with_frozen(1700000000);    // Moodle 4.4+
// or in older versions, manually set timecreated/timemodified
```

## Running tests

```bash
# Single suite
vendor/bin/phpunit --testsuite local_example_testsuite

# Single file
vendor/bin/phpunit local/example/tests/manager_test.php

# Single method
vendor/bin/phpunit --filter test_create_item local/example/tests/manager_test.php

# By group
vendor/bin/phpunit --group local_example

# Coverage (requires xdebug or pcov)
vendor/bin/phpunit --coverage-html coverage/ local/example/tests
```

## Test database

- Separate DB defined in `config.php`: `$CFG->phpunit_prefix = 'phpu_';`
- Reset between tests via transactions — `$this->resetAfterTest()` enables it
- Schema drift error: re-run `php admin/tool/phpunit/cli/init.php`
- "Database was modified" failure means a test mutated DB without `resetAfterTest()`

## Mocking

Moodle prefers integration tests with the real test DB over mocking `$DB`. When you must mock:

```php
$mockDB = $this->createMock(\moodle_database::class);
$mockDB->method('get_record')->willReturn((object)['id' => 1]);
// inject via DI, never replace global
```

Avoid replacing the global `$DB` — breaks isolation.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Forgetting `$this->resetAfterTest()` | Add at start of every DB-touching test |
| Class not `final` | Add `final` (Moodle 4.2+ policy) |
| Missing `@covers` | Add `@covers \Fully\Qualified\Class` |
| Hand-editing `phpunit.xml` | Re-run `admin/tool/phpunit/cli/init.php` |
| Using `parent::setUp()` to reset DB | Use `resetAfterTest()` instead |
| Skipping `clean_returnvalue` on external fn | Always wrap external returns to catch schema bugs |
| `$this->getDataGenerator()` (instance) | Moodle prefers `self::getDataGenerator()` (static) |
| Asserting time with `time()` | Use `mock_clock_with_frozen` or compare with tolerance |

## CI snippet (GitHub Actions)

```yaml
- name: PHPUnit
  run: |
    php admin/tool/phpunit/cli/init.php
    vendor/bin/phpunit --testsuite ${{ matrix.suite }}
```

## References

- PHPUnit in Moodle: https://moodledev.io/general/development/tools/phpunit
- Data generators: https://moodledev.io/docs/apis/subsystems/testing/generators
- Test writing guide: https://moodledev.io/general/development/policies/testing
- Coverage: https://moodledev.io/general/development/tools/phpunit#code-coverage


---

### moodle-plugin-development

> Use when creating, modifying, upgrading, or reviewing Moodle plugins (local, mod, block, format, theme, auth, enrol, report, qtype, filter, repository) - covers version.php, db/install.xml + upgrade.php, db/access.php capabilities, db/services.php web services, lang strings, classes/ PSR-4 autoloading, lib.php hooks, settings.php, privacy provider, and Moodle coding standards.

# Moodle Plugin Development

## Overview

Moodle plugins follow strict frankenstyle naming and a fixed file layout. Every plugin lives under a type-specific directory (`local/`, `mod/`, `blocks/`, `course/format/`, `theme/`, `auth/`, `enrol/`, `report/`, `question/type/`, `filter/`, `repository/`, etc.) and is identified by `<type>_<name>` (e.g., `local_school`, `mod_quiz`, `format_schoolgram`).

**Core principle:** Moodle code must declare `defined('MOODLE_INTERNAL') || die();` at top of every PHP file (except classes under `classes/` autoloaded via PSR-4), use `$DB` for all DB access, use `get_string()` for user-facing text, and bump `version.php` for any DB or capability change.

## When to Use

- Creating new plugin under `local/`, `mod/`, `blocks/`, `course/format/`, `theme/`, etc.
- Adding/modifying DB tables → `db/install.xml` + `db/upgrade.php`
- Adding capabilities → `db/access.php`
- Adding web services / external functions → `db/services.php` + `classes/external/`
- Adding scheduled tasks → `db/tasks.php` + `classes/task/`
- Adding events / observers → `db/events.php` + `classes/event/`
- Adding admin settings page → `settings.php`
- Translating strings → `lang/<lang>/<component>.php`
- Reviewing PR for Moodle coding-style compliance
- Bumping `version.php` after schema/capability change

**Skip when:** working purely on frontend AMD modules without backend changes, or non-Moodle PHP code.

## Plugin Skeleton

Minimum files for a `local_<name>` plugin:

```
local/<name>/
  version.php                    # required: component, version, requires, maturity
  lang/en/local_<name>.php       # required: 'pluginname' string
  lib.php                        # optional: hooks (extend_navigation, pluginfile, etc.)
  settings.php                   # optional: admin settings page
  db/
    install.xml                  # DB schema (edit via /admin/tool/xmldb/)
    upgrade.php                  # versioned upgrade steps
    access.php                   # capabilities
    services.php                 # web service definitions
    tasks.php                    # scheduled tasks
    events.php                   # event observers
    caches.php                   # cache definitions
  classes/                       # PSR-4: \local_<name>\foo\bar -> classes/foo/bar.php
    external/                    # external (web service) functions
    task/                        # scheduled task classes
    event/                       # custom events
    privacy/provider.php         # GDPR provider (REQUIRED)
  templates/                     # Mustache templates
  amd/src/                       # ES modules (built via grunt -> amd/build/)
  tests/                         # PHPUnit + Behat
```

## version.php Template

```php
<?php
defined('MOODLE_INTERNAL') || die();

$plugin->component = 'local_example';      // frankenstyle, must match dir
$plugin->version   = 2026042500;           // YYYYMMDDXX, bump on any db/capability change
$plugin->requires  = 2026100500;           // min Moodle version (5.3 LTS); 2024100700 = 4.5 LTS, 2025041400 = 5.0, 2025100600 = 5.1, 2026042000 = 5.2
$plugin->release   = '1.0.0';
$plugin->maturity  = MATURITY_STABLE;      // ALPHA | BETA | RC | STABLE
$plugin->supported = [405, 503];          // optional: tested branch range (4.5 LTS → 5.3 LTS)
$plugin->dependencies = ['mod_quiz' => 2024100700];  // optional
```

## Detect the target Moodle version first

Before writing code, read the site's core version file — advice differs per branch (`/public` layout, Hooks API, React, route scopes).

```bash
# 5.1+ moves core under public/; older sites have version.php at the root.
f=public/version.php; [ -f "$f" ] || f=version.php
grep -E '^\$(version|branch|release)' "$f"
# $branch = '503' -> 5.3, '405' -> 4.5. $version -> exact build for $plugin->requires.
```

Working inside a plugin repo with no Moodle checkout? Use the plugin's own `$plugin->requires` / `$plugin->supported`, or ask.

| `$branch` | Moodle | `requires` floor | Key differences to apply |
|-----------|--------|------------------|--------------------------|
| `405` | 4.5 LTS | `2024100700` | Hooks API available; no `/public`; Bootstrap 4 utility classes still common |
| `500` | 5.0 | `2025041400` | Bootstrap 5 classes (`ms-*`, `data-bs-*`), `core_ai` |
| `501` | 5.1 | `2025100600` | Core under `public/`; `UPGRADING.md` per component |
| `502` | 5.2 | `2026042000` | PHP 8.3; React in core; Oracle gone |
| `503` | 5.3 LTS | `2026100500` | Route `#[scopeset]` required; Classic theme gone; colour modes |

Never use an API newer than the lowest branch in `$plugin->supported`. When the range spans a breaking change, guard with `class_exists()` / `method_exists()` and note it in `UPGRADING.md`.

## db/install.xml + upgrade.php

- Edit `install.xml` via Moodle XMLDB editor (`Site admin -> Development -> XMLDB editor`) — never hand-edit.
- Every schema change requires:
  1. Bump `$plugin->version` in `version.php`
  2. Add upgrade step in `db/upgrade.php` keyed on old version:

```php
function xmldb_local_example_upgrade($oldversion) {
    global $DB;
    $dbman = $DB->get_manager();

    if ($oldversion < 2026042500) {
        $table = new xmldb_table('local_example_items');
        $field = new xmldb_field('status', XMLDB_TYPE_INTEGER, '4', null,
            XMLDB_NOTNULL, null, '0', 'name');
        if (!$dbman->field_exists($table, $field)) {
            $dbman->add_field($table, $field);
        }
        upgrade_plugin_savepoint(true, 2026042500, 'local', 'example');
    }
    return true;
}
```

## db/access.php Capabilities

```php
$capabilities = [
    'local/example:view' => [
        'captype'      => 'read',
        'contextlevel' => CONTEXT_SYSTEM,
        'archetypes'   => [
            'user'           => CAP_ALLOW,
            'editingteacher' => CAP_ALLOW,
        ],
    ],
];
```

Runtime check: `require_capability('local/example:view', $context);` or `has_capability(...)`.

## db/services.php (Web Services / AJAX)

```php
$functions = [
    'local_example_get_items' => [
        'classname'    => 'local_example\external\get_items',
        'methodname'   => 'execute',
        'description'  => 'Return items',
        'type'         => 'read',
        'ajax'         => true,
        'capabilities' => 'local/example:view',
    ],
];
```

External class extends `\core_external\external_api` (Moodle 4.2+; older = `external_api`) and defines `execute_parameters()`, `execute()`, `execute_returns()`.

## Lang Strings

`lang/en/local_example.php`:

```php
$string['pluginname']    = 'Example';
$string['example:view']  = 'View example';        // capability strings: <plugin>:<cap>
$string['greeting']      = 'Hello, {$a->name}';   // placeholders
```

Use: `get_string('greeting', 'local_example', ['name' => $user->firstname]);`

## DB Access — Always `$DB`

```php
global $DB;
$DB->get_record('local_example_items', ['id' => $id], '*', MUST_EXIST);
$DB->get_records_sql('SELECT * FROM {local_example_items} WHERE status = ?', [1]);
$DB->insert_record('local_example_items', $obj);
$DB->update_record('local_example_items', $obj);
$DB->delete_records('local_example_items', ['id' => $id]);
```

Never `mysqli_*` / `PDO`. Always use `{tablename}` placeholder (Moodle prefixes). Always bind params, never concatenate.

## Hooks via lib.php

Common Moodle callbacks (function name = `<component>_<hookname>`):

- `local_example_extend_navigation(global_navigation $nav)` — add nav nodes
- `local_example_before_http_headers()` — runs before headers
- `local_example_extend_settings_navigation($settingsnav, $context)`
- `local_example_pluginfile($course, $cm, $context, $filearea, $args, $forcedl, $options)` — serve file area

Moodle 4.4+: prefer the new hooks API (`\core\hook\manager`) over magic callbacks where available.

Primary (top) navigation has no lib.php callback: register `\core\hook\navigation\primary_extend` in `db/hooks.php`. A `<component>_extend_navigation_primary()` function is dead code.

## Output — Renderers + Templates

- HTML via `$OUTPUT->render_from_template('local_example/foo', $data)` (Mustache: `templates/foo.mustache`)
- Custom renderer: `classes/output/renderer.php` extends `plugin_renderer_base`
- Never `echo` raw HTML in business logic; always go through renderer or template

## Privacy (GDPR) — Required

**Every** plugin ships `classes/privacy/provider.php` — including local plugins that only expose web services, blocks with no tables, and themes. A missing provider is a Marketplace approval blocker. Always generate it, even when nobody asks. Minimum (no personal data stored):

```php
// classes/privacy/provider.php  (PSR-4: no MOODLE_INTERNAL check)
namespace local_example\privacy;

/**
 * Privacy provider for local_example.
 *
 * @package    local_example
 * @copyright  2026 Your Name <you@example.com>
 * @license    https://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later
 */
class provider implements \core_privacy\local\metadata\null_provider {
    /**
     * Reason this plugin stores no personal data.
     *
     * @return string language string identifier
     */
    public static function get_reason(): string {
        return 'privacy:metadata';
    }
}
```

Plus `$string['privacy:metadata'] = 'The Example plugin does not store any personal data.';` in `lang/en/local_example.php`.

If plugin stores user data, implement `\core_privacy\local\request\plugin\provider` and define `get_metadata`, `export_user_data`, `delete_data_for_user_in_context`, `delete_data_for_users`, `get_contexts_for_userid`, `get_users_in_context`.

## Quick Reference

| Task | File | Bump version? |
|------|------|---------------|
| Add DB table/field | `db/install.xml` + `db/upgrade.php` | Yes |
| Add capability | `db/access.php` + lang string | Yes |
| Add web service fn | `db/services.php` + `classes/external/` | Yes |
| Add scheduled task | `db/tasks.php` + `classes/task/` | Yes |
| Add event observer | `db/events.php` | Yes |
| Add cache definition | `db/caches.php` | Yes |
| Add string | `lang/en/<component>.php` | No |
| Add settings | `settings.php` | No |
| Add template | `templates/*.mustache` | No |
| Add renderer | `classes/output/renderer.php` | No |

## Coding Standards

- 4-space indent, no tabs
- Opening `<?php` on line 1, no closing `?>` at end of pure PHP files
- `defined('MOODLE_INTERNAL') || die();` immediately after the file docblock in every non-class file that is not an entry script: `version.php`, `lib.php`, `locallib.php`, `settings.php`, `db/*.php`, `lang/en/*.php`. Skip it in `classes/` (PSR-4) and in entry scripts that `require_once(__DIR__ . '/../../config.php')`
- **PHPDoc on every class, method and function** (one-line summary + `@param`/`@return`), and a file docblock with `@package`, `@copyright`, `@license`. Missing docblocks are the most common `moodle-cs` error
- **No blank line after an opening brace** — `class foo {` / `function bar() {` / `if (...) {` are followed directly by code (`PSR12.Classes.OpeningBraceSpace`)
- `implements` lists in alphabetical order; short array syntax `[]`, never `array()` or `list()`
- Multi-line function calls: one argument per line, closing `)` on its own line
- snake_case for functions/vars, PascalCase for classes
- Run `vendor/bin/phpcs --standard=moodle <path>` before commit (`local_codechecker` plugin or `moodle-cs` ruleset)
- All user-facing strings via `get_string()`, never hard-coded English
- GPL-3.0-or-later license header on every PHP file

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Hand-editing `install.xml` | Use XMLDB editor at `/admin/tool/xmldb/` |
| Forgetting to bump `version.php` after schema change | Bump + add `upgrade.php` step + `upgrade_plugin_savepoint` |
| Using raw SQL with `{}` quoting wrong | Use `{tablename}` and `?` / named params, never string concat |
| `MOODLE_INTERNAL` check inside `classes/` PSR-4 file | Remove — autoloaded files don't need it |
| Storing user data without privacy provider | Implement `\core_privacy\local\request\plugin\provider` |
| Hard-coded English strings in PHP/Mustache | Move to `lang/en/<component>.php` + `get_string` / `{{#str}}` |
| Forgetting `require_capability()` on entry points | Always `require_login()` + capability check early |
| Not purging caches after `version.php` bump | `php admin/cli/upgrade.php` or Site admin -> Purge caches |
| Direct `$_GET`/`$_POST` access | Use `required_param()` / `optional_param()` with type |
| Missing `sesskey()` check on state-changing requests | Call `require_sesskey()` on POST handlers |

## Plugin Type Cheatsheet

| Type | Dir | Frankenstyle | Extra required files |
|------|-----|--------------|----------------------|
| Local | `local/<name>` | `local_<name>` | none beyond skeleton |
| Activity module | `mod/<name>` | `mod_<name>` | `mod_form.php`, `view.php`, `lib.php` w/ `<name>_add_instance` etc. |
| Block | `blocks/<name>` | `block_<name>` | `block_<name>.php` extends `block_base` |
| Course format | `course/format/<name>` | `format_<name>` | `format.php`, `lib.php` extends `core_courseformat\base` |
| Theme | `theme/<name>` | `theme_<name>` | `config.php`, `scss/`, `layout/` |
| Auth | `auth/<name>` | `auth_<name>` | `auth.php` extends `auth_plugin_base` |
| Enrol | `enrol/<name>` | `enrol_<name>` | `lib.php` extends `enrol_plugin` |
| Question type | `question/type/<name>` | `qtype_<name>` | `questiontype.php`, `question.php`, `renderer.php` |
| Filter | `filter/<name>` | `filter_<name>` | `filter.php` extends `moodle_text_filter` |
| Repository | `repository/<name>` | `repository_<name>` | `lib.php` extends `repository` |

## Security Checklist

- `require_login()` (and `require_capability()`) at top of every entry script
- `require_sesskey()` on every state-changing POST
- `required_param($name, PARAM_INT)` / `optional_param(...)` — never raw `$_REQUEST`
- Use `$DB->...` with placeholders — no SQL concat
- Escape output: `s()`, `format_string()`, `format_text()`
- File serving via `pluginfile.php` + `<component>_pluginfile()` callback, never direct path

## CLI Helpers

```bash
php admin/cli/upgrade.php --non-interactive    # apply pending upgrades
php admin/cli/purge_caches.php                  # clear all caches
php admin/tool/behat/cli/init.php               # init behat tests
vendor/bin/phpunit --testsuite local_example_testsuite
vendor/bin/phpcs --standard=moodle local/example
```

## Testing

- PHPUnit: `tests/<thing>_test.php` extending `advanced_testcase`, use `$this->resetAfterTest()`, generators via `self::getDataGenerator()->get_plugin_generator('local_example')`
- Behat: `tests/behat/*.feature` with `@local_example` tag, step definitions in `tests/behat/behat_local_example.php`

## References

- Moodle Dev Docs: https://moodledev.io
- Plugin types: https://moodledev.io/docs/apis/plugintypes
- Coding style: https://moodledev.io/general/development/policies/codingstyle
- XMLDB: https://moodledev.io/docs/apis/core/dml/xmldb
- Privacy API: https://moodledev.io/docs/apis/subsystems/privacy
- Hooks API (4.4+): https://moodledev.io/docs/apis/core/hooks


---

### moodle-privacy-gdpr

> Use when implementing or reviewing the Moodle privacy provider (GDPR) — null_provider vs request\plugin\provider, get_metadata, export_user_data, delete_data_for_user_in_context, delete_data_for_users, get_contexts_for_userid, get_users_in_context, subsystem links, and core_userlist_provider.

# Moodle Privacy / GDPR

## Overview

Every Moodle plugin **must** declare a privacy provider in `classes/privacy/provider.php`. The provider tells Moodle what user data the plugin stores so that the data export and deletion workflows (Site admin > Users > Privacy) work correctly. Without a provider, the privacy compliance report flags the plugin.

## When to Use

- Creating any new plugin (mandatory)
- Adding a DB table that stores user-identifying data
- Reviewing privacy compliance for plugin directory submission
- Responding to a GDPR data subject request

**Skip when:** the plugin only ships static files / no DB tables — still needs `null_provider` though.

## Decision tree

```
Plugin stores no user-identifying data?
└── implement \core_privacy\local\metadata\null_provider

Plugin stores user data, all of it via core subsystems (files, comments, ratings)?
└── implement \core_privacy\local\metadata\provider
        + link subsystems via add_subsystem_link

Plugin stores user data in its own tables?
└── implement \core_privacy\local\metadata\provider
       + \core_privacy\local\request\plugin\provider
       + \core_privacy\local\request\core_userlist_provider
```

## Null provider (no user data)

```php
<?php
namespace local_example\privacy;
defined('MOODLE_INTERNAL') || die();

class provider implements \core_privacy\local\metadata\null_provider {
    public static function get_reason(): string {
        return 'privacy:metadata';
    }
}
```

Lang string `lang/en/local_example.php`:

```php
$string['privacy:metadata'] = 'The Example plugin does not store any personal data.';
```

## Full provider (plugin tables hold user data)

```php
<?php
namespace local_example\privacy;
defined('MOODLE_INTERNAL') || die();

use core_privacy\local\metadata\collection;
use core_privacy\local\request\approved_contextlist;
use core_privacy\local\request\approved_userlist;
use core_privacy\local\request\contextlist;
use core_privacy\local\request\userlist;
use core_privacy\local\request\writer;

class provider implements
    \core_privacy\local\metadata\provider,
    \core_privacy\local\request\plugin\provider,
    \core_privacy\local\request\core_userlist_provider {

    public static function get_metadata(collection $collection): collection {
        $collection->add_database_table('local_example_items', [
            'userid'      => 'privacy:metadata:items:userid',
            'name'        => 'privacy:metadata:items:name',
            'content'     => 'privacy:metadata:items:content',
            'timecreated' => 'privacy:metadata:items:timecreated',
        ], 'privacy:metadata:items');

        // External system call:
        $collection->add_external_location_link('moodleorg', [
            'username' => 'privacy:metadata:moodleorg:username',
        ], 'privacy:metadata:moodleorg');

        // Subsystem link (files, comments):
        $collection->add_subsystem_link('core_files', [], 'privacy:metadata:filepurpose');

        return $collection;
    }

    public static function get_contexts_for_userid(int $userid): contextlist {
        $contextlist = new contextlist();
        $sql = "SELECT ctx.id
                  FROM {local_example_items} i
                  JOIN {context} ctx ON ctx.contextlevel = :ctxlevel
                                    AND ctx.instanceid = i.courseid
                 WHERE i.userid = :userid";
        $contextlist->add_from_sql($sql, [
            'ctxlevel' => CONTEXT_COURSE,
            'userid'   => $userid,
        ]);
        return $contextlist;
    }

    public static function get_users_in_context(userlist $userlist): void {
        $context = $userlist->get_context();
        if ($context->contextlevel !== CONTEXT_COURSE) {
            return;
        }
        $sql = "SELECT userid FROM {local_example_items} WHERE courseid = :courseid";
        $userlist->add_from_sql('userid', $sql, ['courseid' => $context->instanceid]);
    }

    public static function export_user_data(approved_contextlist $contextlist): void {
        global $DB;
        $user = $contextlist->get_user();
        foreach ($contextlist->get_contexts() as $context) {
            if ($context->contextlevel !== CONTEXT_COURSE) {
                continue;
            }
            $rows = $DB->get_records('local_example_items', [
                'courseid' => $context->instanceid,
                'userid'   => $user->id,
            ]);
            $data = (object)[
                'items' => array_map(fn($r) => [
                    'name'        => $r->name,
                    'content'     => $r->content,
                    'timecreated' => \core_privacy\local\request\transform::datetime($r->timecreated),
                ], $rows),
            ];
            writer::with_context($context)->export_data(
                [get_string('pluginname', 'local_example')],
                $data
            );
        }
    }

    public static function delete_data_for_all_users_in_context(\context $context): void {
        global $DB;
        if ($context->contextlevel !== CONTEXT_COURSE) {
            return;
        }
        $DB->delete_records('local_example_items', ['courseid' => $context->instanceid]);
    }

    public static function delete_data_for_user(approved_contextlist $contextlist): void {
        global $DB;
        $user = $contextlist->get_user();
        foreach ($contextlist->get_contexts() as $context) {
            if ($context->contextlevel !== CONTEXT_COURSE) {
                continue;
            }
            $DB->delete_records('local_example_items', [
                'courseid' => $context->instanceid,
                'userid'   => $user->id,
            ]);
        }
    }

    public static function delete_data_for_users(approved_userlist $userlist): void {
        global $DB;
        $context = $userlist->get_context();
        if ($context->contextlevel !== CONTEXT_COURSE) {
            return;
        }
        [$insql, $params] = $DB->get_in_or_equal($userlist->get_userids(), SQL_PARAMS_NAMED);
        $params['courseid'] = $context->instanceid;
        $DB->delete_records_select('local_example_items',
            "courseid = :courseid AND userid $insql", $params);
    }
}
```

## Required lang strings

```php
$string['privacy:metadata']                       = 'Stores user attendance items.';
$string['privacy:metadata:items']                 = 'Information about user-created items.';
$string['privacy:metadata:items:userid']          = 'The ID of the user who created the item.';
$string['privacy:metadata:items:name']            = 'The name of the item.';
$string['privacy:metadata:items:content']         = 'The body of the item.';
$string['privacy:metadata:items:timecreated']     = 'The time the item was created.';
$string['privacy:metadata:moodleorg']             = 'Items synced to moodle.org.';
$string['privacy:metadata:moodleorg:username']    = 'The username sent to moodle.org.';
$string['privacy:metadata:filepurpose']           = 'Files attached to items.';
```

Every column listed in `add_database_table` and every external location field needs a string.

## Subsystem links

If you use a core subsystem that stores user data on your behalf:

| Subsystem | Constant |
|-----------|----------|
| Files | `'core_files'` |
| Comments | `'core_comment'` |
| Ratings | `'core_rating'` |
| Tags | `'core_tag'` |
| Plagiarism | `'core_plagiarism'` |
| Portfolio | `'core_portfolio'` |
| Logs | `'core_log'` |
| Backup | `'core_backup'` |

```php
$collection->add_subsystem_link('core_files', [], 'privacy:metadata:filepurpose');
```

The subsystem provider handles export/delete; you only declare the link.

## Activity module specifics

Activities also implement `\mod_<name>\privacy\provider` with cm-context awareness. Use `\core_privacy\local\request\helper::get_context_data($context, $user)` to include the activity instance metadata in exports.

## Testing the provider

```php
// tests/privacy/provider_test.php
use core_privacy\tests\provider_testcase;

final class provider_test extends provider_testcase {
    public function test_get_contexts_for_userid(): void {
        $this->resetAfterTest();
        // ... set up data ...
        $contextlist = provider::get_contexts_for_userid($user->id);
        $this->assertCount(1, $contextlist);
    }
}
```

Useful core helper: `\core_privacy\tests\provider_testcase` provides `export_context_data_for_user`, `delete_data_for_user`, etc.

Run all privacy tests:

```bash
vendor/bin/phpunit --group core_privacy
```

## Compliance report

Site admin > Users > Privacy and policies > Plugin privacy registry. Lists every component with its declared metadata. Plugins missing a provider show as **Not yet implemented** (red) — fails moodle.org plugin directory review.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| No provider at all | Add at minimum `null_provider` |
| `null_provider` when DB stores user data | Switch to full provider |
| Missing `core_userlist_provider` | Required since Moodle 3.6+ |
| `add_database_table` columns missing lang strings | Every field needs a `privacy:metadata:...` string |
| `delete_data_for_user_in_context` (old name) | Method is `delete_data_for_user(approved_contextlist)` |
| Forgetting `add_subsystem_link('core_files')` when using files | Add — core files provider handles deletion |
| Returning `transform::datetime` from non-datetime column | Only for unix timestamps |
| `delete_data_for_all_users_in_context` not honoring context level | Always check `$context->contextlevel` first |
| Missing in plugin directory review | All providers required for moodle.org listing |

## References

- Privacy API: https://moodledev.io/docs/apis/subsystems/privacy
- Implementing the API: https://moodledev.io/docs/apis/subsystems/privacy/api
- Subsystems: https://moodledev.io/docs/apis/subsystems/privacy/api#subsystems
- Testing: https://moodledev.io/docs/apis/subsystems/privacy/api#testing


---

### moodle-react-design-system

> Use when building React/TypeScript UI in Moodle 5.2+ — js/esm/src TSX components, @moodle/lms import map, {{#react}} Mustache helper, react_autoinit, html_writer::react_component, react_component_renderable, @moodlehq/design-system components and --mds-* tokens, FloatingUI, grunt esm/react builds, core/esm! AMD shims, React Profiler, Jest tests, theme overrides/swizzle, Boost colour modes (data-bs-theme).

# Moodle React and the Design System

## Overview

Moodle 5.2+ ships React 19, TypeScript and native ES modules alongside AMD. Source lives in `<component>/js/esm/src/*.{ts,tsx}`, is compiled per file by esbuild (no bundling) into `js/esm/build/`, and is resolved in the browser by a `<script type="importmap">` that maps bare specifiers (`react`, `@moodle/lms/...`, `@moodlehq/design-system`) to the ESM endpoint `r.php/.../esm/{jsrev}/...`. Components mount from a `data-react-component` placeholder, emitted by PHP or the `{{#react}}` Mustache helper, and `react_autoinit` mounts them. Styling comes from the Moodle Design System (MDS) components and `--mds-*` tokens.

For classic AMD work (`amd/src`, `js_call_amd`, `core/modal`) use `moodle-amd-javascript`.

## When to Use

- Writing a new React component for a plugin or a theme
- Mounting React from PHP, a renderable, or a Mustache template
- Using MDS components (`Button`, `Badge`, `Dropdown`, `Tooltip`, ...) or tokens
- Calling web services or strings from ESM (`@moodle/lms/core/ajax`, `core/stringUtils`)
- Bridging AMD and ESM in either direction
- Making a plugin work in Boost dark mode
- Writing Jest tests for TSX, or Behat that waits on React

**Skip when:** you are enhancing existing Mustache markup with a small AMD module. Use `moodle-amd-javascript` for that.

## File layout

```
public/local/example/
  js/esm/
    src/                       # TypeScript/TSX source. Edit this
      Greeting.tsx
      services/greetings.ts
    build/                     # generated by grunt. Never hand-edit
      Greeting.js              # production
      Greeting.dev.js(.map)    # served instead when jsrev = -1
    tests/
      Greeting.test.tsx        # Jest; must match **/esm/tests/**/*.test.{ts,tsx}
```

Specifier = `@moodle/lms/<frankenstyle>/<path-without-extension>`:
- `public/local/example/js/esm/src/Greeting.tsx` → `@moodle/lms/local_example/Greeting`
- `public/lib/js/esm/src/mount.ts` → `@moodle/lms/core/mount`

## Component contract

A module that gets mounted must **default-export a React function component**. Props are JSON from the server, so keep them minimal (ids, flags) and fetch the rest.

```tsx
// js/esm/src/Greeting.tsx
import {use, useState, Suspense} from 'react';
import {Button, Badge} from '@moodlehq/design-system';
import {getString} from '@moodle/lms/core/stringUtils';
import {fetchGreetings} from './services/greetings';

type Props = {
    courseid: number;
};

function Label({id}: {id: string}) {
    return <>{use(getString(id, 'local_example'))}</>;
}

export default function Greeting({courseid}: Props) {
    const [count, setCount] = useState<number | null>(null);
    const load = () => fetchGreetings(courseid).then((r) => setCount(r.count));

    return (
        <section aria-labelledby="local-example-heading">
            <h3 id="local-example-heading">
                <Suspense fallback="…"><Label id="greetings" /></Suspense>
            </h3>
            <Button variant="primary" onClick={load} label="Load" />
            {count !== null && <Badge label={String(count)} variant="info" />}
        </section>
    );
}
```

`getString()` returns a stable cached promise, so it is safe with `use()`. Core also ships `@moodle/lms/core/String` (default export, a `<String identifier component params>` component with its own `Suspense`). Never hard-code UI text.

Keep web service calls in a service module, not in components:

```ts
// js/esm/src/services/greetings.ts
import {fetchOne} from '@moodle/lms/core/ajax';

export const fetchGreetings = (courseid: number) =>
    fetchOne<{count: number}>({methodname: 'local_example_get_greetings', args: {courseid}});
```

`fetchMany()` batches calls. The service must be `'ajax' => true` in `db/services.php`.

## Mounting from PHP (5.3+, MDL-89296)

Do not build the `data-react-*` div by hand. Use one of:

```php
use core\output\html_writer;

// 1. Direct placeholder. FULL specifier. Pass props raw; the method json_encodes them.
echo html_writer::react_component('@moodle/lms/local_example/Greeting', ['courseid' => $course->id]);

// 2. From any renderer. SHORT name: '@moodle/lms/' is prepended for you.
echo $OUTPUT->render_react_component('local_example/Greeting', (object) ['courseid' => $course->id]);
```

Or make a renderable React-aware. `renderer_base::render()` uses a `render_<name>()` method first, then `react_component_renderable`, then `named_templatable`:

```php
namespace local_example\output;

use core\output\renderable;
use core\output\renderer_base;
use core\output\react_component_renderable;

final class greeting implements renderable, react_component_renderable {
    public function __construct(private readonly int $courseid) {
    }

    #[\Override]
    public function get_react_component_name(): string {
        return 'local_example/Greeting'; // No '@moodle/lms/' prefix.
    }

    #[\Override]
    public function get_react_component_props(renderer_base $renderer): \stdClass {
        return (object) ['courseid' => $this->courseid];
    }
}

// Caller.
echo $OUTPUT->render(new \local_example\output\greeting($course->id));
```

## Mounting from Mustache (5.2+)

```mustache
{{#react}}
{
    "component": "@moodle/lms/local_example/Greeting",
    "props": {"courseid": {{courseid}}, "title": "{{#str}}pluginname, local_example{{/str}}"},
    "id": "local-example-greeting",
    "class": "local-example-greeting"
}
<p>{{#str}}loading, core{{/str}}</p>
{{/react}}
```

Mustache is rendered first, then the JSON is parsed. Trailing commas are stripped. Invalid JSON falls back to the fallback HTML and reports via `debugging()` at `DEBUG_DEVELOPER`. Extra keys become HTML attributes. `react_autoinit` mounts on DOM ready and uses a `MutationObserver`, so AJAX-inserted placeholders mount and removed ones unmount without extra code. Mounted nodes get `data-react-mounted="1"`.

## Mounting from TS

Only for a dynamic container or when you need the unmount handle:

```ts
import {mountReactApp, unmountReactApp} from '@moodle/lms/core/mount';
import Greeting from '@moodle/lms/local_example/Greeting';

const unmount = mountReactApp(container, Greeting, {courseid: 5}, {id: 'greeting'});
// later: unmount(); or unmountReactApp(container);
```

Never call `createRoot()` on an element that `react_autoinit` already manages.

## Import map and bundles

The import map is built by `core\output\requirements\import_map` (a DI singleton) and served by `core\route\controller\esm_controller`. In 5.3 the built-in specifiers are `@moodle/lms/`, `@moodlehq/design-system`, `react`, `react/`, `react-dom`, `react-dom/`, `@popperjs/`, `@floating-ui/`, `tabbable`, `bootstrap`, `bootstrap/`. Vendor files sit in `lib/bundles/` at the repo root, outside `public/`.

esbuild runs with `bundle: false`. **Any bare import must be in the import map at runtime.** An npm package you `npm install` will not resolve in the browser. To add one in 5.3, listen to `\core\hook\output\before_import_map_config`:

```php
// db/hooks.php: 'hook' => \core\hook\output\before_import_map_config::class,
public static function add_imports(\core\hook\output\before_import_map_config $hook): void {
    // $path is relative to $CFG->root (the dir that contains public/), not $CFG->dirroot.
    $hook->add_import('my-lib', path: 'public/local/example/js/vendor/my-lib');
}
```

FloatingUI (MDL-89232, 5.3) is the positioning engine behind MDS `Tooltip` and `Dropdown`. Prefer those components. If you need it directly, import `@floating-ui/react` (also `/dom`, `/core`, `/react-dom`) instead of Popper.

## AMD ↔ ESM (MDL-88762, 5.3)

`core/config`, `core/pending`, `core/log`, `core/url`, `core/utils`, `core/fetch`, `core/ajax`, `core/localstorage`, `core/sessionstorage` and `core/storagewrapper` are now TypeScript in `public/lib/js/esm/src/`. The AMD IDs still work through the `core/esm!` RequireJS loader plugin (`core/ajax` is a jQuery-Deferred shim over `@moodle/lms/core/ajax`). Existing AMD code needs no change. Prefer ESM-native APIs; add no new AMD patterns to React UI.

```js
// AMD → ESM: named exports, or ':default' for the default export only.
import config from 'core/esm!@moodle/lms/core/config:default';
```

```ts
// ESM → AMD: for modules that have no ESM port yet.
import {requireAsync} from '@moodle/lms/core/amd';
const Notification = await requireAsync<{exception: (e: unknown) => void}>('core/notification');
```

## Design System and colour modes

- `@moodlehq/design-system` exports `ActivityIcon`, `Avatar`, `Badge`, `Breadcrumb`, `Button`, `Checkbox`, `Choicebox`, `CloseButton`, `Dropdown*`, `FavouriteButton`, `Link`, `NavPill`, `Pagination`, `ProgressBar`, `Radio`, `Switch` and `Tooltip`. Types are in `lib/bundles/design-system/js/index.d.ts`.
- Use components first, then mode-aware utilities (`bg-body`, `bg-body-secondary`, `text-body`, `text-body-secondary`, `text-body-emphasis`, `border`), then tokens. Avoid `bg-white`, `bg-light`, `text-dark`, `text-white`, inline styles, and hard-coded colours or spacing.
- Do not restyle MDS component colours. Overrides stop following the mode.

Boost colour modes (5.3, **experimental**, off by default: Boost › Experimental settings › `theme_boost | enablecolourmodes`) write `data-bs-theme="light|dark"` on `<html>`:

```scss
.local-example-panel {
    background-color: var(--mds-bg-surface-default); // was #fff
    color: var(--mds-text-default);
    border: 1px solid var(--mds-border-default);     // was #ddd
}
// A colour that carries meaning: keep the hue, fix both halves.
[data-bs-theme="dark"] .local-example-warning {
    background-color: #302310;
}
```

Never use `@media (prefers-color-scheme: dark)`, because the user and site choice override the OS. Check both light and dark values before swapping `--bs-*` for `--mds-*`, because the two families are not parallel. Server-side: `theme_boost\colour_mode::is_enabled()` and `get_current_mode()`.

## Accessibility

- Target WCAG 2.2 AA: 4.5:1 text contrast, 3:1 for UI and focus indicators, and colour is never the only signal. Check this in **both** modes.
- Use semantic elements and MDS components, which ship ARIA roles and keyboard handling. Name every control with lang strings (`aria-label` from `getString`). Keep focus sensible when content changes.
- Cover pages with `@accessibility` Behat scenarios and run them again with `--colourmode=dark`.

## Testing

Jest (5.3+, MDL-87781) runs on ESM TypeScript only, with ts-jest, jsdom and `@testing-library/react`:

```tsx
// js/esm/tests/Greeting.test.tsx
import {act, render, screen} from '@testing-library/react';
import Greeting from '../src/Greeting';

beforeEach(() => {
    mockString('greetings', 'local_example', 'Greetings');
    mockAmdModule('core/notification', {exception: jest.fn()});
});

it('renders the heading', async () => {
    await act(async () => {
        render(<Greeting courseid={2} />);
    });
    expect(screen.getByText('Greetings')).toBeInTheDocument();
});
```

```bash
npm test                                          # pretest runs grunt jsconfig
npm test -- --testPathPatterns=public/local/example
```

Unmocked strings render as `[identifier, component]`. An unmocked `requireAsync` module throws. Redirect through `@moodle/lms/core/location`'s `redirect()` and assert with `expectRedirect({urlContains})`.

Behat still drives the real UI. `react_autoinit` wraps each mount in `Pending`. Wrap your own async effects so `I wait until the page is ready` holds:

```ts
import Pending from '@moodle/lms/core/pending';
const pending = new Pending('local_example/Greeting:load');
load().finally(() => pending.resolve());
```

## Build and dev tooling

```bash
nvm use && npm ci          # from Moodle root
npx grunt esm              # build all js/esm/src (alias: grunt react); emits .js + .dev.js
npx grunt esm:watch        # esbuild incremental watch (alias: grunt react:watch)
npx grunt eslint:react     # lint TS/TSX with --fix
npx grunt jsconfig         # regenerate tsconfig.aliases.json (gitignored)
npm run swizzle            # theme override wizard (wrap / eject)
```

`grunt watch` does **not** watch React. Running `grunt` inside a `js/esm/src` directory triggers the ESM build.

**React Profiler:** turn off *Site administration › Development › Debugging › Cache JavaScript* (`jsrev = -1`). The ESM endpoint then serves `*.dev.js` and the React DOM development/profiling build, and `mountReactApp` wraps trees in `<Profiler>`. Renders over 16 ms log `console.warn` and over 50 ms log `console.error`. Look for `[react_autoinit]` console messages when debugging mounts. Wrap individual components with `withProfiler(Component, 'id')` from `@moodle/lms/core/profiler`.

**Theme overrides:** a theme overrides `@moodle/lms/<component>/<path>` by placing source at `theme/<name>/js/esm/src/overrides/<component>/<path>.tsx`. Inside an override, import the original as `@moodle/lms/theme-original/...` (or `theme-<parent>/...`), never the bare specifier, or the import loops. Parent themes are **not** searched automatically. Each component's safety for overrides is declared in `js/esm/src/swizzle.json` (`safe`/`risky`/`prohibited`). Set it with `./scripts/swizzle.mjs manifest set`.

## Moodle version notes

| Version | What landed |
|---|---|
| < 5.2 | No React. Use AMD only (`moodle-amd-javascript`) |
| 5.2 | React 19, import map, `@moodle/lms/` scope, `{{#react}}` helper, `react_autoinit`, `core/mount`, Profiler, theme overrides. `grunt react`. Bundles in `lib/js/bundles/` |
| 5.3 LTS | `grunt esm` (`react` is an alias, `esm:dev` deprecated) with `.dev.js` outputs. Bundles moved to `lib/bundles/`. `before_import_map_config` hook. `html_writer::react_component()`, `render_react_component()`, `react_component_renderable` (MDL-89296). FloatingUI (MDL-89232). Core AMD→ESM with `core/esm!` shims (MDL-88762). Jest (MDL-87781). Swizzle CLI. Experimental Boost colour modes |

The 5.3 docs still show some 5.2 paths (`lib/js/bundles`, `grunt react:dev`, `.esbuild/build.mjs`). Check core when the docs and the code disagree.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Named export only | `react_autoinit` mounts `module.default`. Default-export the component |
| Hand-writing `data-react-component`/`data-react-props` | Use `html_writer::react_component()` or `react_component_renderable` |
| `json_encode($props)` before `react_component()` | Pass the raw array/object. The method encodes it |
| Full specifier in `get_react_component_name()` | Give the short `local_example/Greeting`. Core prepends `@moodle/lms/` |
| `import x from 'some-npm-lib'` | No bundling. Register it via `before_import_map_config` or drop it |
| Editing `js/esm/build/` | Edit `js/esm/src/`, run `npx grunt esm` |
| Relying on `grunt watch` for TSX | Use `grunt esm:watch` |
| `grunt react:dev` on 5.3 | Not registered in 5.3.0. Use `grunt esm`; dev builds are emitted automatically |
| Passing whole data objects as props | Pass ids. Fetch in a service module |
| Literal `#fff` / `text-dark` / `prefers-color-scheme` | Use `--mds-*` tokens or `bg-body`/`text-body`, and scope to `[data-bs-theme="dark"]` |
| Bare `@moodle/lms/...` import of the overridden component inside an override | Use `@moodle/lms/theme-original/...` |
| Async effect without `Pending` | Behat flakes. Wrap with `@moodle/lms/core/pending` |
| Jest test for an AMD module | Jest runs ESM only. Test the ESM layer and use `mockAmdModule()` |

## References

- React overview: https://moodledev.io/docs/5.3/guides/javascript/react
- Frontend development (props, services, styling): https://moodledev.io/docs/5.3/guides/frontend
- Build tools: https://moodledev.io/docs/5.3/guides/javascript/react/buildtools
- Import maps: https://moodledev.io/docs/5.3/guides/javascript/react/importmap
- Mustache helper and autoinit: https://moodledev.io/docs/5.3/guides/javascript/react/reactautoinit
- React Profiler: https://moodledev.io/docs/5.3/guides/javascript/react/profiler
- Jest testing: https://moodledev.io/docs/5.3/guides/javascript/react/testing
- Theming components / swizzle: https://moodledev.io/docs/5.3/guides/javascript/react/theming
- Colour modes: https://moodledev.io/docs/5.3/guides/colourmodes
- TypeScript coding style: https://moodledev.io/general/development/policies/codingstyle/typescript
- Core reference implementation: `public/blocks/timeline/` (Timeline.tsx, repository.ts, js/esm/tests/)
- Tracker: MDL-89296, MDL-89232, MDL-88762, MDL-87781


---

### moodle-report-builder

> Use when building Moodle Report builder (core_reportbuilder) reports — system reports (system_report, system_report_factory::create), custom report sources (datasource), entities, columns, filters, conditions, joins/table aliases, row actions, can_view() permissions, default columns/conditions, core_reportbuilder_testcase/generator tests, Behat steps, or migrating table_sql/flexible_table to system reports.

# Moodle Report Builder

## Overview

`core_reportbuilder` builds tabular reports from reusable **entities** (a table plus its columns, filters and conditions). Two report types share the base class `\core_reportbuilder\local\report\base`:

- **System report** (`\core_reportbuilder\system_report`) — fixed, code-defined report embedded in your own page. Replaces `table_sql`.
- **Datasource** (`\core_reportbuilder\datasource`) — a report *source* that admins/users pick in *Reports > Report builder > Custom reports* and configure themselves.

Both get sorting, paging, filters, downloads and AJAX reloads for free.

## When to Use

- Fixed listing in your plugin UI, scoped by page params (course, module), with row actions/bulk checkboxes → **system report**
- Letting admins design their own reports (custom columns, conditions, schedules, audiences, card view) over your data → **datasource** (auto-discovered)
- Both → write the **entity** once, reuse it in a system report and a datasource
- Replacing a `table_sql` / `flexible_table` listing

**Skip when:** output is not tabular, or needs per-row complex forms/inline editing beyond what column callbacks + actions give you.

## File layout

| Class | Path | Namespace |
|---|---|---|
| Entity | `classes/reportbuilder/local/entities/item.php` | `local_example\reportbuilder\local\entities` |
| System report | `classes/reportbuilder/local/systemreports/items.php` | `local_example\reportbuilder\local\systemreports` |
| Datasource | `classes/reportbuilder/datasource/items.php` | `local_example\reportbuilder\datasource` (**required** — discovered via this namespace) |

Column/filter unique identifiers are `<entityname>:<name>` (e.g. `item:name`). Entity name defaults to the class short name.

## Entity

```php
<?php
namespace local_example\reportbuilder\local\entities;

use lang_string;
use core_reportbuilder\local\entities\base;
use core_reportbuilder\local\filters\{select, text};
use core_reportbuilder\local\helpers\format;
use core_reportbuilder\local\report\{column, filter};

class item extends base {
    protected function get_default_tables(): array {
        return ['local_example_item']; // Every table this entity references.
    }

    protected function get_default_entity_title(): lang_string {
        return new lang_string('item', 'local_example');
    }

    protected function get_available_columns(): array {
        $alias = $this->get_table_alias('local_example_item');

        $columns[] = (new column('name', new lang_string('name'), $this->get_entity_name()))
            ->set_type(column::TYPE_TEXT)
            ->add_fields("{$alias}.name")
            ->set_is_sortable(true)
            ->add_callback(static fn(?string $name): string => format_string((string) $name));

        $columns[] = (new column('timecreated', new lang_string('timecreated', 'core_reportbuilder'),
                $this->get_entity_name()))
            ->set_type(column::TYPE_TIMESTAMP)
            ->add_fields("{$alias}.timecreated")
            ->set_is_sortable(true)
            ->add_callback([format::class, 'userdate']);

        return $columns;
    }

    protected function get_available_filters(): array {
        $alias = $this->get_table_alias('local_example_item');

        $filters[] = new filter(text::class, 'name', new lang_string('name'),
            $this->get_entity_name(), "{$alias}.name");

        $filters[] = (new filter(select::class, 'status', new lang_string('status'),
            $this->get_entity_name(), "{$alias}.status"))
            ->set_options_callback(static fn(): array => [
                0 => get_string('draft', 'local_example'), 1 => get_string('published', 'local_example')]);

        return $filters;
    }
    // get_available_conditions() defaults to get_available_filters().
}
```

Column callback signature: `function($value, stdClass $row, $additionalarguments, ?string $aggregation): string`. `$value` is the first field; make it nullable for left-joined entities. Types: `TYPE_INTEGER`, `TYPE_TEXT`, `TYPE_TIMESTAMP`, `TYPE_BOOLEAN`, `TYPE_FLOAT`, `TYPE_LONGTEXT` — type drives available aggregations and the `$value` cast.

Filter types (`core_reportbuilder\local\filters\*`): `text`, `number`, `date`, `duration`, `filesize`, `boolean_select`, `select`, `autocomplete`, `category`, `cohort`, `course_selector`, `user`, `tags`. Use `set_options()` / `set_options_callback()` for `select`; `set_limited_operators()` to restrict operators. Formatter helpers (`core_reportbuilder\local\helpers\format`): `userdate`, `format_time`, `boolean_as_text`, `percent`.

## Joins and table aliases

- Aliases are generated per entity instance — **always** read them via `$entity->get_table_alias('table')`; never hardcode `u.` / `c.`.
- Join an entity to the report with `$entity->add_join("LEFT JOIN {...} {$alias} ON ...")` **before** `add_entity()` — `add_entity()` calls `initialise()`, which bakes the entity's joins into its columns/filters.
- Chained entities: carry the parent's joins forward: `$user->add_joins($member->get_joins())->add_join(...)`.
- Same entity twice (e.g. author + modifier user): `(new user())->set_entity_name('modifier')`, else "Duplicate entity name".
- Table already joined by another entity: `$entity->set_table_join_alias('context', $existingalias)`; the entity's own join builders must check `has_table_join_alias()` and return `''` (see core_cohort `cohort` entity).

## System report

```php
<?php
namespace local_example\reportbuilder\local\systemreports;

use lang_string;
use moodle_url;
use pix_icon;
use stdClass;
use core_reportbuilder\system_report;
use core_reportbuilder\local\entities\user;
use core_reportbuilder\local\helpers\database;
use core_reportbuilder\local\report\action;
use local_example\reportbuilder\local\entities\item;

class items extends system_report {
    protected function initialise(): void {
        $item = new item();
        $alias = $item->get_table_alias('local_example_item');
        $this->set_main_table('local_example_item', $alias);
        $this->add_entity($item);

        $user = new user();
        $ualias = $user->get_table_alias('user');
        $this->add_entity($user->add_join("JOIN {user} {$ualias} ON {$ualias}.id = {$alias}.userid"));

        // Fields needed by actions / row classes / checkboxes, independent of visible columns.
        $this->add_base_fields("{$alias}.id, {$alias}.status");

        $param = database::generate_param_name();
        $this->add_base_condition_sql("{$alias}.courseid = :{$param}",
            [$param => $this->get_parameter('courseid', 0, PARAM_INT)]);

        $this->add_columns_from_entities(['item:name', 'user:fullname', 'item:timecreated']);
        $this->add_filters_from_entities(['item:name', 'item:status']);
        $this->set_initial_sort_column('item:timecreated', SORT_DESC);

        // ':id' is replaced from the row's base fields.
        $this->add_action((new action(new moodle_url('/local/example/edit.php', ['id' => ':id']),
            new pix_icon('t/edit', ''), [], false, new lang_string('edit')))
            ->add_callback(static fn(stdClass $row): bool => (int) $row->status === 0));

        $this->set_downloadable(true, get_string('items', 'local_example'));
    }

    protected function can_view(): bool {
        return has_capability('local/example:viewitems', $this->get_context());
    }
    // Optional: get_row_class(stdClass $row): string, row_callback(stdClass $row): void.
}
```

```php
// Page script (e.g. local/example/items.php):
use core_reportbuilder\system_report_factory;
use local_example\reportbuilder\local\systemreports\items;

$report = system_report_factory::create(items::class, $context, '', '', 0, ['courseid' => $course->id]);
echo $OUTPUT->header();
echo $report->output();
echo $OUTPUT->footer();
```

- `can_view()` is re-checked on every AJAX page/sort/filter request — page-level `require_capability()` is not enough. Base it on `$this->get_context()` and `get_parameter()`.
- Parameters must be simple scalars; read them with `$this->get_parameter($name, $default, PARAM_*)`.
- Action placeholders (`:id`) in URL params and attributes resolve from row fields — add them via `add_base_fields()`. Callbacks returning `false` hide the action; `add_action_divider()` separates groups.
- Bulk selection: `set_checkbox_toggleall(fn(stdClass $row): ?array => [$row->id, $label])`; return `null` to omit a row's checkbox.
- Report-level button: `set_report_action(new \core_reportbuilder\output\report_action(...))` (5.0+). Custom filter UI: `set_filter_form_default(false)`.
- System reports can also add one-off columns directly: `$this->add_column(new column('x', $title, $item->get_entity_name()))`.

## Datasource (custom report source)

```php
<?php
namespace local_example\reportbuilder\datasource;

use core_reportbuilder\datasource;
use core_reportbuilder\local\entities\user;
use core_reportbuilder\local\filters\select;
use local_example\reportbuilder\local\entities\item;

class items extends datasource {
    public static function get_name(): string { return get_string('items', 'local_example'); }

    protected function initialise(): void {
        $item = new item();
        $alias = $item->get_table_alias('local_example_item');
        $this->set_main_table('local_example_item', $alias);
        $this->add_entity($item);

        $user = new user();
        $ualias = $user->get_table_alias('user');
        $this->add_entity($user->add_join("LEFT JOIN {user} {$ualias} ON {$ualias}.id = {$alias}.userid"));

        $this->add_all_from_entities(); // Expose every column/filter/condition.
    }

    public function get_default_columns(): array { return ['item:name', 'user:fullname', 'item:timecreated']; }

    public function get_default_filters(): array { return ['item:name', 'item:status']; }

    public function get_default_conditions(): array { return ['item:status']; }

    public function get_default_condition_values(): array {
        return ['item:status_operator' => select::EQUAL_TO, 'item:status_value' => 1];
    }

    public function get_default_column_sorting(): array { return ['item:name' => SORT_ASC]; }
}
```

- Defaults apply only when the report is created with "Include default setup". Datasources have no `can_view()` — access is via `moodle/reportbuilder:*` capabilities and report audiences.
- Hide a source conditionally (feature disabled) by overriding `public static function is_available(): bool`.
- Limit exposure: `add_all_from_entity('user', $columns, $filters, $conditions)` or `add_columns_from_entity('user', include: [...], exclude: [...])` (wildcards like `customfield*`).

## Migrating from table_sql / flexible_table

| `table_sql` | System report |
|---|---|
| `set_sql($fields, $from, $where, $params)` | `set_main_table()` + entity `add_join()` + `add_base_condition_sql()` |
| `define_columns()` / `define_headers()` | `add_column_from_entity()` / `add_column()` with `lang_string` title |
| `col_<name>($row)` | Column `add_callback()` (or `set_callback()` to replace entity's) |
| `other_cols()` / actions column | `add_action()` with `:field` placeholders |
| `sortable(true, 'x', SORT_DESC)` | `set_initial_sort_column('entity:x', SORT_DESC)` |
| `no_sorting('x')` | `->set_is_sortable(false)` |
| `is_downloadable()` / `show_download_buttons_at()` | `set_downloadable(true, $filename)` |
| `get_row_class()` | Same-named `system_report` override |
| `pagesize()` | `set_default_per_page()` |
| Custom `moodleform` filter + `$where` | Entity filters + `add_filters_from_entities()` |
| `require_capability()` on page | Keep it, **and** implement `can_view()` |

Steps: build the entity from the old SELECT columns; move `col_*` bodies to column callbacks; move permission logic into `can_view()`; replace `$table->out()` with `system_report_factory::create(...)->output()`; delete the `table_sql` subclass; update Behat (table markup and filter UI change).

## Testing

```php
<?php
namespace local_example\reportbuilder\datasource;

use core_reportbuilder\local\filters\text;
use core_reportbuilder\tests\core_reportbuilder_testcase;

final class items_test extends core_reportbuilder_testcase {
    public function test_datasource_filter(): void {
        $this->resetAfterTest();
        // ... create local_example_item rows ...

        $generator = $this->getDataGenerator()->get_plugin_generator('core_reportbuilder');
        $report = $generator->create_report(['name' => 'Items', 'source' => items::class, 'default' => 0]);
        $generator->create_column(['reportid' => $report->get('id'), 'uniqueidentifier' => 'item:name']);
        $generator->create_filter(['reportid' => $report->get('id'), 'uniqueidentifier' => 'item:name']);

        $content = $this->get_custom_report_content($report->get('id'), 0,
            ['item:name_operator' => text::IS_EQUAL_TO, 'item:name_value' => 'Widget']);
        $this->assertEquals([['Widget']], array_map('array_values', $content));
    }
}
```

Add a `test_stress_datasource()` guarded by `PHPUNIT_LONGTEST` calling `datasource_stress_test_columns()`, `datasource_stress_test_columns_aggregation()` and `datasource_stress_test_conditions($source, 'item:name')` — it creates a report per column/condition and catches broken SQL. Generator (`core_reportbuilder_generator`): `create_report`, `create_column`, `create_filter`, `create_condition`, `create_audience`, `create_schedule`. Filter value keys are `<uniqueidentifier>_operator` / `_value` (date: `_from` / `_to`). System reports: assert row count with `\core_reportbuilder\local\helpers\report::get_report_row_count($reportid, $parameters)` (5.0+), and test `can_view()` by expecting `\core_reportbuilder\exception\report_access_exception` from `system_report_factory::create()`.

## Behat

```gherkin
Given the following "core_reportbuilder > Reports" exist:
  | name     | source                                       | default |
  | My items | local_example\reportbuilder\datasource\items | 0       |
And the following "core_reportbuilder > Columns" exist:
  | report   | uniqueidentifier |
  | My items | item:name        |
And I am on the "My items" "reportbuilder > View" page logged in as "admin"
And I click on "Filters" "button"
And I set the following fields in the "Name" "core_reportbuilder > Filter" to these values:
  | Name operator | Is equal to |
  | Name value    | Widget      |
And I click on "Apply" "button" in the "[data-region='report-filters']" "css_element"
Then I should see "Widget"
# On a system report page, open a row's action menu:
And I press "Edit" action in the "Widget" report row
```

Generators: `Reports`, `Columns`, `Conditions`, `Filters`, `Audiences`, `Schedules`. Page types: `reportbuilder > Editor`, `reportbuilder > View`. Named selectors: `core_reportbuilder > Filter`, `core_reportbuilder > Condition`, `core_reportbuilder > Audience`.

## Moodle version notes

| Moodle | Change (see `public/reportbuilder/UPGRADING.md`) |
|---|---|
| 4.5 LTS | `add_columns_from_entity()` / `add_filters_from_entity()` moved to base (usable in system reports); system report `set_aggregation()`; exceptions moved to `core_reportbuilder\exception\*`; `format::format_time()` |
| 5.0 | `core_reportbuilder_testcase` → autoloaded `core_reportbuilder\tests\core_reportbuilder_testcase` (`tests/helpers.php` deprecated); `get_default_tables()` abstract (`get_default_table_aliases()` removed); `set_report_action()`, `set_report_info_container()`; column `set_help_icon()`; `report::get_report_row_count()`; custom sort fields must be in the column's fields; `select` filter rejects unknown values, ≤2 options hides operator (Behat impact) |
| 5.1 | `report_action` accepts `pix_icon`; pluggable schedule types (`<component>\reportbuilder\schedule\<type>`); `column::get_effective_type()` |
| 5.2 | Base entity `initialise()` auto-loads `get_available_columns/filters/conditions()`; `add_*_from_entity()` accept entity instances; `add_all_from_entities()` honours given order; `user_filter_manager::reset_all()` deprecated → `reset()` |
| 5.3 LTS | Columns **sortable by default** (`set_is_sortable(false)` to opt out); entity joins auto-prepended to its columns/filters/conditions; `set_main_table()` alias mandatory, new `set_main_table_sql()`; `get_main_table()` deprecated → `get_main_table_sql()`; `add_fields()` accepts array; `column::add_header_attributes()`; `week`/`month`/`year` aggregations |

**Supporting 4.5–5.3 in one codebase:** in 4.5 `initialise()` is abstract on entities — implement it yourself (loop `add_column()`, `add_filter()`, `add_condition()`, `return $this`), call `->add_joins($this->get_joins())` on each column/filter, and keep `set_is_sortable(true)`. All are harmless on 5.3. In tests, `require_once("{$CFG->dirroot}/reportbuilder/tests/helpers.php")` and extend `\core_reportbuilder_testcase` until 4.5 support is dropped.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Datasource outside `<component>\reportbuilder\datasource` | Not discovered — move it, purge caches |
| `add_join()` called after `add_entity()` | Join first — `add_entity()` initialises the entity |
| Security only in the page script | Implement `can_view()`; AJAX requests bypass the page |
| Action placeholder `:field` not in `add_base_fields()` | Placeholder unresolved / wrong value |
| Non-nullable callback `$value` on LEFT JOINed entity | `?string $value` — NULL rows throw TypeError |
| Unformatted user text in callbacks | `format_string()` / `format_text()` with context |
| Hardcoded SQL param names (`:courseid`) | `database::generate_param_name()` — collisions across entities |
| Expecting a 5.3 column to be unsortable by omission | Columns default sortable in 5.3; call `set_is_sortable(false)` |

## References

- Report builder API: https://moodledev.io/docs/apis/core/reportbuilder
- Upgrade notes: https://github.com/moodle/moodle/blob/main/public/reportbuilder/UPGRADING.md
- Base classes: `public/reportbuilder/classes/{system_report,datasource,system_report_factory}.php`, `public/reportbuilder/classes/local/{entities/base,report/column,report/filter,report/action}.php`
- Reference implementation: `public/cohort/classes/reportbuilder/` (entity, datasource, system report) and `public/cohort/tests/reportbuilder/datasource/cohorts_test.php`
- Test helpers: `public/reportbuilder/tests/classes/core_reportbuilder_testcase.php`, `public/reportbuilder/tests/generator/lib.php`, `public/reportbuilder/tests/behat/behat_reportbuilder.php`


---

### moodle-routing-rest-api

> Use when building Moodle Routing Engine routes or the REST API v2 — #[route] attribute, classes/route/api, route\controller, route\shim, /api/rest/v2, r.php, routerconfigured, path_parameter/query_parameter/header_object, payload_response, OpenAPI/Swagger, #[scopeset], #[unscoped_resource], OAuth2 server, personal access tokens, route_testcase, \core\di injection.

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


---

### moodle-security-audit

> Use when reviewing or hardening Moodle plugin code for security — capability checks, sesskey CSRF, input validation, SQL injection, XSS, file serving, SSRF, IDOR, secrets handling, and Moodle's specific anti-patterns.

# Moodle Security Audit

## Overview

Moodle has framework-level protections (capability system, sesskey, `$DB` placeholders, output escaping) — but only if used. Most Moodle plugin CVEs come from skipping these. This skill enforces the checklist.

## When to Use

- Reviewing a PR for security
- Auditing existing plugin code
- Responding to a vulnerability report
- Pre-submission review for moodle.org plugin directory

**Skip when:** writing new feature code (use `moodle-plugin-development` — it covers the basics).

## Audit checklist (every entry script)

```php
require('../../config.php');                            // bootstrap
require_login();                                        // 1. session + cookies
$context = context_course::instance($courseid);         // 2. context
$PAGE->set_context($context);
require_capability('local/example:view', $context);     // 3. capability
require_sesskey();                                      // 4. CSRF (POST only)

$id   = required_param('id', PARAM_INT);                // 5. typed input
$name = optional_param('name', '', PARAM_TEXT);
```

Order matters. `require_login` before `context_*::instance` because login resolves $USER.

## 1. Authentication — `require_login()`

| Variant | Use |
|---------|-----|
| `require_login()` | Logged-in user, any context |
| `require_login($course)` | Logged-in + enrolled in course |
| `require_login($course, true, $cm)` | Logged-in + activity-level access |
| `require_admin()` | Site admin only |
| `require_login(null, false)` | Skips guest auto-login (rare) |

**Bug:** Forgetting `require_login()` on AJAX endpoints. AJAX still needs it — session might be valid but unauthorized.

## 2. Authorization — capabilities

```php
require_capability('local/example:edit', $context);
// or for soft check:
if (!has_capability('local/example:edit', $context)) {
    redirect(...);
}
```

**Bug — IDOR (Insecure Direct Object Reference):**

```php
// BAD — checks site-level cap, but $item belongs to a course user can't access
$item = $DB->get_record('local_example_items', ['id' => $id], '*', MUST_EXIST);
require_capability('local/example:view', context_system::instance());

// GOOD — derive context from the object
$item = $DB->get_record('local_example_items', ['id' => $id], '*', MUST_EXIST);
$context = context_course::instance($item->courseid);
require_capability('local/example:view', $context);
```

Always derive `$context` from the **object** being acted on, not from URL params.

## 3. CSRF — sesskey

Every state-changing request (POST, GET that mutates) needs:

```php
require_sesskey();
```

In forms via `formslib`: `MoodleQuickForm` adds it automatically. In raw HTML forms:

```php
<input type="hidden" name="sesskey" value="<?php echo sesskey(); ?>">
```

In AJAX `core/ajax`: token attached automatically. In raw `fetch`:

```javascript
import {sesskey} from 'core/config';
// include in body
```

**Bug:** GET request that mutates DB without sesskey check.

## 4. Input — never raw `$_GET`/`$_POST`/`$_REQUEST`

```php
$id    = required_param('id', PARAM_INT);                // throws if missing
$name  = optional_param('name', '', PARAM_TEXT);
$ids   = required_param_array('ids', PARAM_INT);
$tags  = optional_param_array('tags', [], PARAM_RAW);
```

`PARAM_RAW` accepts any input — use only with explicit downstream sanitization. `PARAM_TEXT` strips tags; `PARAM_NOTAGS` is similar; `PARAM_CLEANHTML` allows safe HTML.

**Bug:** `$_REQUEST['id']` direct access — bypasses type coercion, vulnerable to type juggling.

## 5. SQL — placeholders only

```php
// GOOD
$DB->get_records_sql('SELECT * FROM {local_example_items} WHERE name = ?', [$name]);
$DB->get_records_sql('... WHERE name = :name', ['name' => $name]);
$DB->get_records('local_example_items', ['courseid' => $cid]);

// BAD — concatenation
$DB->get_records_sql("SELECT * FROM {local_example_items} WHERE name = '$name'");

// SUBTLE BUG — string interpolation in IN clause
$ids = implode(',', $idarray);
$DB->get_records_sql("... WHERE id IN ($ids)");

// FIX — get_in_or_equal
[$insql, $params] = $DB->get_in_or_equal($idarray);
$DB->get_records_sql("... WHERE id $insql", $params);
```

**Bug:** Building `LIKE` patterns by concatenation — use `$DB->sql_like()` + `$DB->sql_like_escape()`.

```php
$pattern = '%' . $DB->sql_like_escape($search) . '%';
$where = $DB->sql_like('name', '?', false);   // case-insensitive
$DB->get_records_sql("SELECT * FROM {t} WHERE $where", [$pattern]);
```

## 6. Output — escape everything

| Function | Use |
|----------|-----|
| `s($str)` | Escape for HTML attribute / text |
| `format_string($str, true, ['context' => $c])` | Plain string with filters (multi-lang, etc.) |
| `format_text($html, FORMAT_HTML, ['context' => $c])` | Rich text — runs filters + cleans |
| `clean_text($str, FORMAT_HTML)` | Strip dangerous tags |
| `html_writer::tag('div', $content, $attrs)` | Build HTML safely |
| `$OUTPUT->render_from_template(...)` | Mustache auto-escapes `{{var}}`; raw via `{{{var}}}` |

**Always pass `context`** to `format_string`/`format_text` — controls which filters run.

**Bug:** `echo $row->name` directly — XSS if name contains tags.

```mustache
{{name}}        ← escaped (safe)
{{{name}}}      ← raw HTML (dangerous unless format_text'd in PHP first)
```

## 7. File serving — `pluginfile.php`

Never expose `$CFG->dataroot` paths directly. File areas served via `pluginfile.php` callback in `lib.php`:

```php
function local_example_pluginfile($course, $cm, $context, $filearea, $args, $forcedl, $options = []) {
    require_login($course, false, $cm);

    if ($filearea !== 'attachments') {
        return false;
    }

    $itemid = (int)array_shift($args);
    require_capability('local/example:viewfile', $context);

    $filename = array_pop($args);
    $filepath = '/' . implode('/', $args) . '/';
    $filepath = $filepath === '//' ? '/' : $filepath;

    $fs = get_file_storage();
    $file = $fs->get_file($context->id, 'local_example', $filearea, $itemid, $filepath, $filename);
    if (!$file || $file->is_directory()) {
        return false;
    }

    send_stored_file($file, 0, 0, $forcedl, $options);
}
```

**Bug:** Skipping capability check inside callback. Yes, `pluginfile.php` does session auth but **not** plugin-specific authorization.

## 8. SSRF / external HTTP

```php
$curl = new \curl();                        // Moodle's curl wrapper
$response = $curl->get($url);
```

`\curl` respects `$CFG->curlsecurityblockedhosts` + `$CFG->curlsecurityallowedport`. **Don't** use raw `curl_exec()` or `file_get_contents($url)` for user-supplied URLs.

```php
// Validate URL belongs to allowed scheme
$url = clean_param($url, PARAM_URL);
if (!$url) {
    throw new moodle_exception('invalidurl');
}
```

## 9. File uploads

- Always go through Moodle's draft area + `file_save_draft_area_files`
- Check MIME via `\core_form\filetypes_util` or `accept` filemanager option
- Set `maxfiles`, `maxbytes`, `accepted_types`
- Never trust client-provided `$_FILES['file']['type']`

## 10. Secrets

- Never commit tokens / API keys to `version.php` / source
- Store in `mdl_config_plugins` via `set_config('apikey', $value, 'local_example')`
- Read with `get_config('local_example', 'apikey')`
- For very sensitive data, encrypt with `\core\encryption` (Moodle 4.0+)

## 11. Logging

User actions trigger events; events flow to logs. **Don't log sensitive data:**

```php
// BAD
debugging("Token: $token");

// GOOD
debugging('Token issued for user ' . $userid);
```

## 12. Redirect open-redirect

```php
// BAD
$next = optional_param('returnto', '', PARAM_URL);
redirect($next);

// GOOD — whitelist or use moodle_url
$next = new moodle_url($next);
if ($next->get_host() !== (new moodle_url($CFG->wwwroot))->get_host()) {
    throw new moodle_exception('invalidurl');
}
redirect($next);
```

## Anti-patterns checklist

| Anti-pattern | Fix |
|--------------|-----|
| `$_GET['id']` | `required_param('id', PARAM_INT)` |
| Raw SQL concat | Placeholders `?` or `:name` |
| `echo $userdata` | `s()` / `format_string` / `format_text` |
| Missing `require_login()` | Add at top of every entry script |
| Missing `require_capability()` | Check on object's context, not arbitrary system |
| Missing `require_sesskey()` on POST | Always |
| Direct `$CFG->dataroot` access | Go through `\file_storage` |
| `eval()` / `create_function()` | Never |
| `unserialize($userdata)` | Never on user input — use JSON |
| `file_get_contents($userurl)` | Use `\curl` wrapper |
| `print_error()` | Deprecated — `throw new \moodle_exception(...)` |
| Hard-coded admin user check (`$USER->id == 2`) | `is_siteadmin()` or capability |
| Trusting `$_SERVER['HTTP_*']` | Check `$_SERVER['SERVER_NAME']` instead; headers spoofable |
| `md5($password)` for new code | `password_hash()` / Moodle's `hash_internal_user_password()` |
| Skipping cap check in `pluginfile` callback | Add explicitly — session auth ≠ authorization |

## Static analysis

```bash
# Moodle's local_codechecker (phpcs)
phpcs --standard=moodle local/example

# Psalm / PHPStan with Moodle stubs (community projects)
# https://github.com/MoodleHQ/moodle-local_codechecker
```

## Reporting vulnerabilities upstream

Found a bug in Moodle core? **Don't open a public issue.** Email `security@moodle.org` per the [Moodle security policy](https://moodle.org/security/).

## References

- Security overview: https://moodledev.io/general/development/policies/security
- Output escaping: https://moodledev.io/docs/apis/subsystems/output#escaping-content
- Capabilities: https://moodledev.io/docs/apis/subsystems/access
- File API: https://moodledev.io/docs/apis/subsystems/files
- DML placeholders: https://moodledev.io/docs/apis/core/dml#placeholders
- Reporting security: https://moodle.org/security/


---

### moodle-theme-development

> Use when developing Moodle themes — Boost child themes, theme/yourtheme/config.php, SCSS pre/post hooks, layouts, Mustache template overrides, theme settings, $OUTPUT renderer overrides, and theme designer mode.

# Moodle Theme Development

## Overview

Moodle themes live under `theme/<name>/`. Almost all custom themes inherit from **Boost** (the bundled Bootstrap 5–based theme since 4.0). Override SCSS, layouts, and templates rather than building from scratch.

**Moodle 5.3 LTS:** Classic theme removed from core — `$THEME->parents = ['classic']` breaks; re-parent to `boost`. Boost gains experimental colour modes (`data-bs-theme` on `<html>`, Bootstrap 5.3 API); use Design System tokens / CSS variables (`var(--bs-body-bg)`), never hard-coded hex, so themes survive dark mode.

## When to Use

- Branding a Moodle install (logo, colors, fonts)
- Adding theme-level layout overrides
- Overriding a core Mustache template
- Adding theme settings (admin can configure)
- Per-tenant theming via category themes

**Skip when:** changing plugin UI — modify the plugin's own templates/SCSS.

## Theme skeleton

```
theme/yourtheme/
  config.php                    # required: theme manifest
  version.php                   # required: component, version, requires
  lib.php                       # SCSS hooks, post-process callbacks
  settings.php                  # admin settings
  lang/en/theme_yourtheme.php   # required: pluginname
  scss/
    pre.scss                    # injected BEFORE Boost SCSS (variables)
    post.scss                   # injected AFTER Boost SCSS (overrides)
    preset/                     # full preset alternatives
  layout/
    columns2.php                # override Boost's two-column layout
    drawers.php                 # 4.0+ default layout
    columns1.php
    secure.php
    embedded.php
    login.php
    maintenance.php
  templates/                    # override core Mustache (mirror path)
    core/
      navbar.mustache
  classes/
    output/
      core_renderer.php         # extend Boost's core_renderer
  pix/
    favicon.ico
    logo.png
```

## config.php

```php
<?php
defined('MOODLE_INTERNAL') || die();

$THEME->name             = 'yourtheme';
$THEME->parents          = ['boost'];                           // inherit
$THEME->sheets           = [];                                  // CSS files (SCSS preferred)
$THEME->editor_sheets    = [];
$THEME->scss             = function($theme) {
    return theme_yourtheme_get_main_scss_content($theme);       // see lib.php
};
$THEME->layouts          = [
    // override only the layouts you change; rest inherit from Boost
    'frontpage' => [
        'file' => 'columns2.php',
        'regions' => ['side-pre'],
        'defaultregion' => 'side-pre',
    ],
];
$THEME->enable_dock      = false;
$THEME->yuicssmodules    = [];
$THEME->rendererfactory  = 'theme_overridden_renderer_factory';
$THEME->prescsscallback  = 'theme_yourtheme_get_pre_scss';
$THEME->extrascsscallback = 'theme_yourtheme_get_extra_scss';
$THEME->iconsystem       = \core\output\icon_system::FONTAWESOME;
$THEME->haseditswitch    = true;
$THEME->usescourseindex  = true;
$THEME->precompiledcsscallback = 'theme_yourtheme_get_precompiled_css';
$THEME->addblockposition = BLOCK_ADDBLOCK_POSITION_FLATNAV;
```

## lib.php — SCSS pipeline

```php
<?php
defined('MOODLE_INTERNAL') || die();

function theme_yourtheme_get_main_scss_content($theme): string {
    global $CFG;
    $boost = file_get_contents($CFG->dirroot . '/theme/boost/scss/preset/default.scss');
    $custom = file_get_contents(__DIR__ . '/scss/post.scss');
    return $boost . "\n" . $custom;
}

function theme_yourtheme_get_pre_scss($theme): string {
    $scss = '';
    $configurable = [
        'brandcolor' => ['primary'],
    ];
    foreach ($configurable as $configkey => $vars) {
        $value = $theme->settings->{$configkey} ?? null;
        if (empty($value)) {
            continue;
        }
        foreach ($vars as $var) {
            $scss .= '$' . $var . ': ' . $value . ";\n";
        }
    }
    $scss .= file_get_contents(__DIR__ . '/scss/pre.scss');
    return $scss;
}

function theme_yourtheme_get_extra_scss($theme): string {
    return $theme->settings->scss ?? '';
}
```

`pre.scss` runs before Boost — defines variables (`$primary`, `$body-bg`, etc.).
`post.scss` runs after — overrides classes that already exist.

## Theme settings

`settings.php`:

```php
<?php
defined('MOODLE_INTERNAL') || die();

if ($ADMIN->fulltree) {
    $settings = new theme_boost_admin_settingspage_tabs(
        'themesettingyourtheme',
        get_string('configtitle', 'theme_yourtheme')
    );

    // General tab
    $page = new admin_settingpage('theme_yourtheme_general',
        get_string('generalsettings', 'theme_boost'));

    // Color
    $page->add(new admin_setting_configcolourpicker(
        'theme_yourtheme/brandcolor',
        get_string('brandcolor', 'theme_yourtheme'),
        get_string('brandcolor_desc', 'theme_yourtheme'),
        '#0f6fc5'
    ));

    // Logo
    $page->add(new admin_setting_configstoredfile(
        'theme_yourtheme/logo',
        get_string('logo', 'theme_yourtheme'),
        get_string('logo_desc', 'theme_yourtheme'),
        'logo', 0,
        ['maxfiles' => 1, 'accepted_types' => ['.png', '.svg']]
    ));

    // Raw SCSS
    $page->add(new admin_setting_scsscode(
        'theme_yourtheme/scss',
        get_string('rawscss', 'theme_boost'),
        get_string('rawscss_desc', 'theme_boost'),
        '',
        PARAM_RAW
    ));

    $settings->add($page);
}
```

## Layout files

`layout/columns2.php` controls page structure:

```php
<?php
require_once($CFG->dirroot . '/theme/boost/layout/common.php');

$secondarynavigation = false;
$overflow = '';
if ($PAGE->has_secondary_navigation()) {
    $secondarynavigation = true;
    // ...
}

$templatecontext = [
    'sitename' => format_string($SITE->fullname),
    'output' => $OUTPUT,
    'sidepreblocks' => $blockshtml,
    'hasblocks' => strpos($blockshtml, 'data-block=') !== false,
    'bodyattributes' => $bodyattributes,
    'secondarynavigation' => $secondarynavigation,
];

echo $OUTPUT->render_from_template('theme_yourtheme/columns2', $templatecontext);
```

Mustache layout at `templates/columns2.mustache` — copy from Boost and modify.

## Renderer override

`classes/output/core_renderer.php`:

```php
<?php
namespace theme_yourtheme\output;
defined('MOODLE_INTERNAL') || die();

class core_renderer extends \theme_boost\output\core_renderer {
    public function favicon(): \moodle_url {
        $logo = $this->page->theme->setting_file_url('favicon', 'favicon');
        return $logo ? new \moodle_url($logo) : parent::favicon();
    }
}
```

Activated by `$THEME->rendererfactory = 'theme_overridden_renderer_factory';` in `config.php`.

## Template override

To override `core/navbar.mustache`, copy to `theme/yourtheme/templates/core/navbar.mustache`. Moodle resolves theme templates first.

## Theme designer mode (DEV ONLY)

```php
// config.php
$CFG->themedesignermode = true;
```

Disables CSS caching — every page rebuilds SCSS. **Never** in production — kills performance.

After changing SCSS in production: Site admin > Development > Purge caches > "Theme caches".

## SCSS variables (Boost defaults)

```scss
// pre.scss — override before Boost imports
$primary:   #0f6fc5;
$secondary: #6c757d;
$success:   #5cb85c;
$danger:    #d9534f;
$warning:   #f0ad4e;
$info:      #5bc0de;
$body-bg:   #fff;
$body-color: #1d2125;
$font-family-sans-serif: 'Inter', sans-serif;
$navbar-height: 60px;
```

Full list: `theme/boost/scss/moodle/_variables.scss`.

## Per-category / per-cohort theme

Site admin > Appearance > Themes > Theme settings:
- Allow theme changes per-course/category
- `$THEME->allowedscss` for tenant-controlled SCSS

Programmatic:

```php
$category = $DB->get_record('course_categories', ['id' => $catid]);
$category->theme = 'yourtheme';
$DB->update_record('course_categories', $category);
```

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Editing Boost directly | Create child theme inheriting Boost |
| Theme designer mode in production | Disable, purge theme caches |
| Forgetting `theme_overridden_renderer_factory` | Renderer overrides won't load |
| Heavy logic in `lib.php` SCSS callback | Cache via `precompiledcsscallback` |
| Hardcoded colors in templates | Use CSS variables / SCSS vars from pre.scss |
| Bumping `version.php` not enough | Also purge caches: `php admin/cli/purge_caches.php` |
| Missing FontAwesome icon system | `$THEME->iconsystem = \core\output\icon_system::FONTAWESOME` |
| Layout file echoes raw HTML | Render via Mustache for theme overridability |
| SCSS contrast ratios fail AA | See `moodle-accessibility` skill |
| Logo / favicon as raw URL | Use `admin_setting_configstoredfile` + `setting_file_url` |

## Build + cache

```bash
# After SCSS changes (production)
php admin/cli/purge_caches.php

# Theme designer mode (dev) — auto-rebuild
# config.php: $CFG->themedesignermode = true;

# Build SCSS to CSS once for inspection
php admin/cli/build_theme_css.php --themes=yourtheme
```

## References

- Themes: https://moodledev.io/docs/apis/plugintypes/theme
- Boost theme: https://moodledev.io/docs/apis/plugintypes/theme/boost
- SCSS: https://moodledev.io/docs/apis/plugintypes/theme#scss
- Layouts: https://moodledev.io/docs/apis/plugintypes/theme/layouts
- Theme settings: https://moodledev.io/docs/apis/plugintypes/theme/settings
- Override templates: https://moodledev.io/docs/apis/subsystems/output/templates#overriding-templates


---

### moodle-upgrade-migration

> Use when upgrading a Moodle plugin across versions, fixing deprecated API usage, or migrating to Moodle 4.x/5.x (incl. 5.1/5.2/5.3 LTS) conventions — print_error, add_to_log, formslib changes, external_api namespace, Hooks API, /public doc-root, Routing Engine, PSR-4 migration, PHP 8.1–8.4 upgrades, and required upgrade.txt notes.

# Moodle Upgrade & Migration

## Overview

Moodle deprecates aggressively but rarely removes. Code from Moodle 2.x often still runs in 4.5 — but uses APIs that emit warnings, fail PHP 8 strict checks, or block plugin directory acceptance. This skill catalogs the migration path from each generation.

## When to Use

- Upgrading a plugin to support a newer Moodle version
- Resolving deprecation warnings
- Migrating to PHP 8.1 / 8.2 / 8.3 / 8.4
- Plugin directory submission rejection ("uses deprecated API")
- Cross-version compat (`$plugin->requires` bump)

## Strategy

1. Bump `$plugin->requires` to your minimum target Moodle version
2. Replace deprecated APIs (table below)
3. Add `upgrade.txt` to document changes
4. Run `phpcs --standard=moodle` + visual smoke test
5. Bump `$plugin->version` + add `db/upgrade.php` step if schema changed

## Deprecation table

| Old | New | Since |
|-----|-----|-------|
| `print_error('errkey', 'comp')` | `throw new \moodle_exception('errkey', 'comp')` | 3.7 |
| `add_to_log()` | Trigger an event class | 2.7 |
| `notify('text', 'notifyproblem')` | `\core\notification::error('text')` | 3.0 |
| `redirect($url, 'msg', 0)` | `redirect($url, 'msg', null, \core\notification::INFO)` | 3.0 |
| `external_api` (bare) | `\core_external\external_api` | 4.2 |
| `external_function_parameters` etc. | `\core_external\...` | 4.2 |
| `$mform->setHelpButton()` | `$mform->addHelpButton()` | 2.0 |
| Magic callbacks `<comp>_extend_navigation` | Hooks API `\core\hook\...` (where applicable) | 4.4 |
| `\core\session\manager::write_close()` | Same — but check if needed | — |
| `mtrace()` in non-CLI | Use `debugging()` or proper logger | — |
| `cleardoubleslashes` | Use `clean_param($url, PARAM_URL)` | — |
| `addslashes()` for DB | Use `$DB->...` placeholders | 2.0 |
| `mysql_*` functions | `$DB` always | 2.0 |
| `userdate($t, '', false)` (no timezone) | Pass timezone or use `core_date::get_user_timezone_object()` | 3.2 |
| `create_function()` | Closures `function() { }` | PHP 7.2 removed |
| `each($array)` | `foreach` | PHP 7.2 removed |
| `assert($string)` | Real expression | PHP 7.2+ |
| `(unset)` cast | Plain `unset()` | PHP 7.2+ |
| `\Mustache_Engine` direct | `$OUTPUT->render_from_template` | — |
| `cm_info::get_modinfo` second arg | API change in 3.4 | 3.4 |
| `format_text` no `context` | Always pass `['context' => $context]` | 2.0 |
| `\html_writer::nonempty_tag` | Use `html_writer::tag` with check | 3.5 |
| `\stdClass` w/o `: \stdClass` return type in PHP 8.1+ | Add return types | 8.1 |

## PHP version migrations

### → PHP 8.0

- `each()`, `create_function()` removed
- `'string' . null` warns — explicit cast
- Negative string offset behavior changed
- Named arguments — Moodle prohibits in public APIs (positional only)

### → PHP 8.1

- Implicit nullable parameters `(string $x = null)` deprecated → `(?string $x = null)`
- `Returning by reference from a void function`
- Internal classes `#[\AllowDynamicProperties]` if you set undeclared properties
- `tempnam`, `parse_url` minor signature changes

### → PHP 8.2

- Dynamic properties on user classes deprecated
- `${...}` string interpolation deprecated → `{$...}`
- `utf8_encode`/`utf8_decode` deprecated

### → PHP 8.3

- `#[\Override]` attribute encouraged
- `Date_Create_From_Format` strict-ness
- Typed class constants supported

### → PHP 8.4

- Implicit nullable params now hard-deprecated: `function f(string $x = null)` → `function f(?string $x = null)`
- Optional param before required param deprecated — reorder so optionals come last
- `E_STRICT` constant removed (was already a no-op)
- `trigger_error(..., E_USER_ERROR)` deprecated — throw an exception instead
- CSV functions: `fputcsv()` / `fgetcsv()` / `str_getcsv()` default `$escape` deprecated — pass `''` explicitly to opt out of legacy escape
- `xml_set_*_handler` string-callable form deprecated — pass `[$obj, 'method']` or first-class callable
- `mysqli_kill()`, `mysqli_refresh()`, `mysqli_ping()` deprecated — irrelevant to Moodle ($DB layer), but flag in custom code
- `DatePeriod` ISO8601 string constructor deprecated → `DatePeriod::createFromISO8601String()`
- `mb_trim()`, `mb_ltrim()`, `mb_rtrim()` added — prefer over manual regex trimming for multibyte

## Moodle 3.x → 4.x

### Theme

- 3.x default theme `Clean` removed; use Boost
- 4.0 introduced course index, secondary navigation, drawers
- Layouts: `frontpage`, `mydashboard`, `incourse`, `course` may need overrides

### Hooks API (4.4+)

Old:
```php
function local_example_extend_navigation(global_navigation $nav) { /* ... */ }
```

New (where supported):
```php
// db/hooks.php
$callbacks = [
    [
        'hook'     => \core\hook\navigation\primary_extend::class,
        'callback' => '\local_example\hooks\navigation::extend_primary',
    ],
];
```

```php
// classes/hooks/navigation.php
namespace local_example\hooks;
class navigation {
    public static function extend_primary(\core\hook\navigation\primary_extend $hook): void {
        $hook->get_primary_view()->add(/* ... */);
    }
}
```

Magic callbacks still work in 4.4+; Hooks API is preferred for new code, required for some new extension points.

### External API namespace

```php
// Pre-4.2
class get_items extends external_api { /* ... */ }

// 4.2+
use core_external\external_api;
use core_external\external_function_parameters;
class get_items extends external_api { /* ... */ }
```

Compatibility shim: 4.2+ aliases bare names to namespaced for back-compat — but new code should use namespaced.

### Course format API

`format_<name>` plugins migrated from `format_base` to `\core_courseformat\base`:

```php
// classes/output/courseformat/content.php
namespace format_yourname\output\courseformat;
class content extends \core_courseformat\output\local\content { /* ... */ }
```

3.x format plugins need full rewrite for 4.0+.

## Moodle 4.x → 5.x

### 5.0 (2025-04)

- PHP 8.2 minimum
- Bootstrap 5 fully replaces Bootstrap 4 utility classes
  - `.sr-only` → `.visually-hidden`
  - `.float-left` → `.float-start`
  - `.ml-*` → `.ms-*`
  - `data-toggle` → `data-bs-toggle`
- Some 4.x deprecations finalize
- New AI subsystem (`\core_ai`)

### 5.1 (2025-10-06)

- **PHP 8.2 min, 8.3 & 8.4 supported.** Sodium ext required. 64-bit only. `max_input_vars` ≥ 5000.
- **`/public` document root.** Web server must point at `<moodleroot>/public`. Plugins still live above (`/local/...`, `/mod/...`) — installer relocates; manual moves needed for in-place upgrades.
- **Routing Engine** (optional, BC-safe) — new request dispatcher + cleaner URLs.
- Deprecations:
  - `file_encode_url()` deprecated → use `moodle_url::make_pluginfile_url()`
  - Device-related theme functions final-deprecated
  - Quiz callback classes/functions deprecated (see `mod/quiz/UPGRADING.md`)
  - `course/changenumsections.php` page removed
  - Course "max sections" setting removed
- DB prefix max length now 10 chars.
- Always check per-component `UPGRADING.md` (5.1 replaces `upgrade.txt` for API change notes).

### 5.2 (2026-04-20)

- **PHP 8.3 min, 8.4 supported.**
- **Upgrade path:** must come from 4.4 or later. Older → upgrade through 4.4/5.0/5.1 first.
- **Oracle DB removed.** Minimums bumped: PostgreSQL 16, MySQL 8.4, MariaDB 10.11, SQL Server 2019.
- **React in core** — base library available via importmaps; new UI code may use React components.
- Composer support for third-party library installation in plugins.
- OpenTelemetry integration.
- Final deprecations:
  - `core/modal_factory`, `core/modal_registry` (AMD) — use `core/modal` directly
  - Pre-PHP 7 style constructors removed (no method named after class)
  - Everything in `lib/deprecatedlib.php` from ≤ 4.4 removed
- New/expanded web services: `site_info`, `mobile_config`, `choice_results`.

### 5.3 LTS (2026-10-05, build `2026100500`)

- **LTS.** General support to 2027-10-04, security support to 2029-10-01. Default target for new plugins + next migration baseline after 4.5 LTS.
- **PHP 8.3 min, 8.4 supported.** Sodium, 64-bit, `max_input_vars` ≥ 5000 (unchanged from 5.2).
- **Upgrade path:** from 4.4 or later.
- **DB minimums raised:** PostgreSQL 17, MariaDB 11.4. MySQL 8.4, SQL Server 2019 unchanged.
- **Classic theme removed from core** (MDL-88351). Child themes of `classic` must re-parent to `boost`.
- Deprecations:
  - Legacy bare `\external_*` classes (`\external_api`, `\external_value`, `\external_single_structure`, ...) deprecated (MDL-81225) → use `\core_external\*`. Drop any ≤ 4.1 `class_alias` shims.
  - `FEATURE_GROUPMEMBERSONLY` deprecated (MDL-83231) — remove from `<mod>_supports()`.
  - Methods in `user/lib.php` migrating to classes (MDL-82650) — check `user/UPGRADING.md`.
  - Heavily used AMD modules converted to ESM (MDL-88762) — check `UPGRADING.md` before importing core JS by old path.
- New APIs:
  - **Linear navigation:** formats opt in via `uses_linear_navigation()`; `cm_info::get_navigation_url()` / `set_navigation_url()` / `reset_navigation_url()` to change Previous/Next targets.
  - **Sticky footer:** `$PAGE->set_supplementary_content(action_link)`.
  - **Route scopes:** every `route\api` route needs `#[scopeset]` or `#[unscoped_resource]` — core PHPUnit test fails otherwise. OAuth2 + personal access tokens checked against scopes.
  - **Boost colour modes** (experimental, `data-bs-theme`). Use Design System tokens / Bootstrap utilities, not literal colours.
  - Symfony Console for CLI (MDL-85847), DI container injection via PHP attributes (MDL-89528), PHP API for mounting React components (MDL-89296), FloatingUI bundle, mail filtering/mutation API (MDL-69724), improved `extend_user_menu` hook (MDL-88938), `\core_auth\validate_user` for WS validation (MDL-88580).
  - Built-in OAuth 2 server + personal access tokens; asynchronous course deletion; run scheduled task now (async).
  - AI subsystem: Anthropic Claude provider plugin; DB action tables normalised (MDL-89123) — custom AI providers/actions must recheck.

Always check `/public/lib/upgrade.txt` (path changed in 5.1) and per-component `UPGRADING.md` for the target version.

## upgrade.txt convention

`<plugin>/upgrade.txt`:

```
This files describes API changes in /local/example/*,
information provided here is intended especially for developers.

=== 1.5.0 ===
* The deprecated function local_example_old_thing() has been removed. Use local_example_new_thing() instead.
* New \local_example\hooks\foo class for the navigation hook (Moodle 4.4+).

=== 1.4.0 ===
* New web service local_example_export_csv.
```

Mirrors Moodle's own `lib/upgrade.txt`. Plugin directory reviewers read it.

## db/upgrade.php cumulative example

```php
<?php
defined('MOODLE_INTERNAL') || die();

function xmldb_local_example_upgrade($oldversion) {
    global $DB;
    $dbman = $DB->get_manager();

    if ($oldversion < 2024010100) {
        $table = new xmldb_table('local_example_items');
        $field = new xmldb_field('status', XMLDB_TYPE_INTEGER, '4', null,
            XMLDB_NOTNULL, null, '0', 'name');
        if (!$dbman->field_exists($table, $field)) {
            $dbman->add_field($table, $field);
        }
        upgrade_plugin_savepoint(true, 2024010100, 'local', 'example');
    }

    if ($oldversion < 2024050100) {
        // Drop legacy index
        $table = new xmldb_table('local_example_items');
        $index = new xmldb_index('legacy_idx', XMLDB_INDEX_NOTUNIQUE, ['userid']);
        if ($dbman->index_exists($table, $index)) {
            $dbman->drop_index($table, $index);
        }
        upgrade_plugin_savepoint(true, 2024050100, 'local', 'example');
    }

    if ($oldversion < 2025010100) {
        // Data migration — chunked to avoid memory blow
        $rs = $DB->get_recordset_select('local_example_items', 'metadata IS NULL');
        foreach ($rs as $r) {
            $r->metadata = json_encode([]);
            $DB->update_record('local_example_items', $r);
        }
        $rs->close();
        upgrade_plugin_savepoint(true, 2025010100, 'local', 'example');
    }

    return true;
}
```

Each `if` block targets one historical version. Never delete past blocks — sites may upgrade through multiple versions.

## Compatibility shim pattern

For plugins supporting multiple Moodle versions:

```php
if (class_exists('\core_external\external_api')) {
    class_alias('\core_external\external_api', '\local_example\compat\external_api');
} else {
    class_alias('\external_api', '\local_example\compat\external_api');
}
```

Or guard with `\core\plugin_manager::get_remote_plugin_info` and `moodle_major_version()`:

```php
if (version_compare(moodle_major_version(), '4.4', '>=')) {
    // Hooks API path
} else {
    // Magic callback fallback
}
```

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Bumping `$plugin->requires` without testing on min version | Test against `$plugin->requires` Moodle release |
| Removing `db/upgrade.php` blocks | Keep all historical blocks |
| Skipping `upgrade_plugin_savepoint` | Required — marks step as done |
| Adding new field without `field_exists` guard | Use guard in case site is mid-upgrade |
| Forgetting `upgrade.txt` | Plugin directory reviewers expect it |
| Removing deprecated function used by other plugins | Mark deprecated for one major, then remove |
| Using PHP 8.2 features without bumping `$plugin->requires` Moodle | Match Moodle's PHP min |
| `print_error` left after migration | Replace with `throw new moodle_exception` |
| `external_api` namespace mismatch breaking 4.1 | Use compatibility alias |

## Tools

```bash
# Find deprecated API usage
phpcs --standard=moodle --report=summary local/example
moodle-cs/standards/Moodle/...

# Find PHP version issues
phpcompatinfo analyser:run local/example
phpstan analyse local/example --level=5
```

## References

- Plugin upgrade flow: https://moodledev.io/docs/guides/migrating
- API deprecations: https://moodledev.io/general/development/policies/deprecation
- upgrade.txt format: https://moodledev.io/general/development/policies/codingstyle#upgrade
- Hooks API: https://moodledev.io/docs/apis/core/hooks
- Per-version notes: https://moodledev.io/general/releases


---

### moodle-web-services

> Use when adding/calling Moodle web services or external functions — db/services.php, classes/external/, REST/SOAP/AJAX protocols, tokens, capabilities, parameters/returns schemas, file uploads, and rate limiting.

# Moodle Web Services

## Overview

Moodle exposes plugin functions as web services via `db/services.php` + `classes/external/<fn>.php`. Same function is callable as REST, AJAX, SOAP, or XMLRPC. Authentication is token-based for external clients, session-based for AJAX. All inputs/outputs are typed via `external_value` / `external_single_structure` / `external_multiple_structure`.

## When to Use

- Adding a function callable from mobile app, AMD JS, or external system
- Defining a service (bundle of functions) for an external client
- Issuing/managing tokens
- Returning files via web service
- Debugging "Invalid response value" or "Missing required parameter"

**Skip when:** building UI-only PHP (no remote callers) — use `moodle-plugin-development`.

## File layout

```
<plugin>/
  db/services.php                                # function + service definitions
  classes/external/get_items.php                 # one file per external function
  classes/external/get_items_returns.php         # (optional) split returns
  lang/en/<component>.php                        # service descriptions + privacy:metadata
  classes/privacy/provider.php                   # REQUIRED even for WS-only plugins (null_provider if no personal data)
  version.php, db/access.php                     # bump version on any services.php change
```

A web-service plugin is still a plugin: it needs `version.php`, `classes/privacy/provider.php` and `lang/en`. See `moodle-plugin-development`.

## db/services.php

```php
<?php
defined('MOODLE_INTERNAL') || die();

$functions = [
    'local_example_get_items' => [
        'classname'    => 'local_example\external\get_items',
        'methodname'   => 'execute',                // default: 'execute'
        'description'  => 'Return items in a course',
        'type'         => 'read',                   // 'read' or 'write'
        'ajax'         => true,                     // callable from core/ajax
        'capabilities' => 'local/example:view',     // checked in addition to per-method checks
        'services'     => [MOODLE_OFFICIAL_MOBILE_SERVICE], // expose to mobile
    ],
    'local_example_mark_present' => [
        'classname'    => 'local_example\external\mark_present',
        'description'  => 'Mark a user present',
        'type'         => 'write',
        'ajax'         => true,
        'capabilities' => 'local/example:mark',
    ],
];

$services = [
    'Example REST API' => [
        'functions'         => array_keys($functions),
        'restrictedusers'   => 1,        // require explicit user assignment
        'enabled'           => 1,
        'shortname'         => 'local_example_api',
        'downloadfiles'     => 1,
        'uploadfiles'       => 0,
    ],
];
```

After editing: bump `version.php`, run `php admin/cli/upgrade.php`.

## External function class

```php
<?php
namespace local_example\external;
defined('MOODLE_INTERNAL') || die();

use core_external\external_api;
use core_external\external_function_parameters;
use core_external\external_value;
use core_external\external_single_structure;
use core_external\external_multiple_structure;

class get_items extends external_api {

    public static function execute_parameters(): external_function_parameters {
        return new external_function_parameters([
            'courseid' => new external_value(PARAM_INT, 'Course ID'),
            'limit'    => new external_value(PARAM_INT, 'Max items', VALUE_DEFAULT, 50),
        ]);
    }

    public static function execute(int $courseid, int $limit = 50): array {
        global $DB, $USER;

        // 1. Validate params (re-runs schema, normalizes types)
        $params = self::validate_parameters(self::execute_parameters(), [
            'courseid' => $courseid,
            'limit'    => $limit,
        ]);

        // 2. Validate context + capability
        $context = \context_course::instance($params['courseid']);
        self::validate_context($context);
        require_capability('local/example:view', $context);

        // 3. Business logic
        $rows = $DB->get_records('local_example_items',
            ['courseid' => $params['courseid']], 'timecreated DESC', '*', 0, $params['limit']);

        return array_values(array_map(fn($r) => [
            'id'   => (int)$r->id,
            'name' => format_string($r->name, true, ['context' => $context]),
            'time' => (int)$r->timecreated,
        ], $rows));
    }

    public static function execute_returns(): external_multiple_structure {
        return new external_multiple_structure(
            new external_single_structure([
                'id'   => new external_value(PARAM_INT, 'ID'),
                'name' => new external_value(PARAM_TEXT, 'Name'),
                'time' => new external_value(PARAM_INT, 'Created timestamp'),
            ])
        );
    }
}
```

**Required ordering inside `execute()`:**
1. `validate_parameters()`
2. `validate_context()`
3. `require_capability()`
4. business logic
5. format output (`format_string`, `format_text` with context)

Skipping any of (1)-(3) is a security bug.

## Moodle version notes

| Moodle | Namespace |
|--------|-----------|
| 5.3+   | `core_external\*` only — bare `\external_*` aliases deprecated (MDL-81225) |
| 4.2+   | `core_external\external_api` (etc.) |
| ≤ 4.1  | bare `external_api` (no namespace) |

**5.3 REST routes (Routing Engine):** every class in `route\api` must carry `#[scopeset]` or `#[unscoped_resource]` next to `#[route]` — core PHPUnit enforces it. OAuth2 / personal access tokens are checked against scopes *and* capabilities; still call `require_capability()`.

For 4.2+ compatibility wrappers, see `lib/classes/external/`.

## Parameter types (PARAM_*)

| Constant | Use |
|----------|-----|
| `PARAM_INT` | Integers |
| `PARAM_FLOAT` | Decimals |
| `PARAM_BOOL` | true/false |
| `PARAM_TEXT` | Plain text (strips tags) |
| `PARAM_RAW` | Untrusted text — use only if you re-format on output |
| `PARAM_NOTAGS` | Strips tags, keeps entities |
| `PARAM_CLEANHTML` | Sanitized HTML |
| `PARAM_ALPHANUM` | a-zA-Z0-9 |
| `PARAM_ALPHA` | a-zA-Z |
| `PARAM_USERNAME` | Validates Moodle username |
| `PARAM_EMAIL` | Validates email |
| `PARAM_URL` | Validates URL |
| `PARAM_FILE` | Filename (no path) |
| `PARAM_PATH` | Path (no `..`) |
| `PARAM_COMPONENT` | frankenstyle (`local_example`) |
| `PARAM_CAPABILITY` | `local/example:view` |
| `PARAM_PLUGIN` | `<name>` part |
| `PARAM_AREA` | File area names |
| `PARAM_BASE64` | Base64 |

VALUE_REQUIRED (default), VALUE_OPTIONAL (omit from response if null), VALUE_DEFAULT (with default).

## Calling from REST

```bash
TOKEN=abcdef0123456789
SITE=https://moodle.example.com

curl -X POST "$SITE/webservice/rest/server.php" \
  -d "wstoken=$TOKEN" \
  -d "moodlewsrestformat=json" \
  -d "wsfunction=local_example_get_items" \
  -d "courseid=5" \
  -d "limit=10"
```

Response on error:

```json
{"exception":"invalid_parameter_exception","errorcode":"invalidparameter","message":"..."}
```

## Calling from AJAX (browser)

```javascript
import Ajax from 'core/ajax';

const [items] = await Ajax.call([{
    methodname: 'local_example_get_items',
    args: {courseid: 5, limit: 10},
}]);
```

Requires `'ajax' => true` in `db/services.php`. Session cookie auths; no token needed.

## Token issuance

```bash
# Site admin > Server > Web services > Manage tokens
# or programmatically:
```

```php
$service = $DB->get_record('external_services', ['shortname' => 'local_example_api']);
$token = \core_external\util::generate_token(
    EXTERNAL_TOKEN_PERMANENT,
    $service,
    $userid,
    \context_system::instance()
);
```

## File uploads via web service

1. Upload to draft area: `POST /webservice/upload.php?token=$T&filearea=draft&itemid=0`
2. Returns `itemid`
3. Pass that `itemid` to your function via a `PARAM_INT` param
4. In `execute()`, move from draft to plugin area:

```php
file_save_draft_area_files($params['draftitemid'], $context->id,
    'local_example', 'attachments', $itemid,
    ['subdirs' => 0, 'maxfiles' => 5]);
```

Service must have `uploadfiles => 1`.

## File downloads

Set `downloadfiles => 1` on service, serve via `pluginfile.php`. Token-authed clients append `?token=$T` to pluginfile URLs.

## Rate limiting

No built-in per-token rate limit. Options:
- `\core\session\manager::is_loggedinas()` checks
- Custom middleware via `lib/setuplib.php` hook
- Reverse-proxy rate limit (nginx `limit_req`)

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Skipping `validate_parameters()` | Always call first — ensures types match schema |
| Skipping `validate_context()` | Required for capability + permission scoping |
| Returning unformatted user text | Run through `format_string()` / `format_text()` with context |
| Schema mismatch in returns | Wrap response with `clean_returnvalue` in tests |
| Wrong namespace pre-4.2 | Use `external_api` bare; for 4.2+ use `core_external\external_api` |
| `'ajax' => true` missing for browser calls | Calls fail with `accessexception` |
| Not bumping `version.php` after `db/services.php` change | Service won't register — bump + upgrade |
| Token user lacks required capability | `require_capability` fails — assign user to service or grant cap |
| `restrictedusers => 1` but no users assigned | Site admin > Server > Web services > Authorised users |
| `MOODLE_OFFICIAL_MOBILE_SERVICE` exposes more than intended | Audit — only add functions safe for mobile app |

## Testing

```php
// tests/external/get_items_test.php
$this->setUser($user);
$result = get_items::execute($course->id, 10);
$result = external_api::clean_returnvalue(get_items::execute_returns(), $result);
$this->assertCount(2, $result);
```

`clean_returnvalue` is mandatory — catches return schema bugs.

## References

- Web services overview: https://moodledev.io/docs/apis/subsystems/external/services
- Writing a function: https://moodledev.io/docs/apis/subsystems/external/writing-a-function
- Calling from JS: https://moodledev.io/docs/apis/subsystems/external/writing-a-service#calling-from-javascript
- File uploads: https://moodledev.io/docs/apis/subsystems/external/files
- Token API: https://moodledev.io/docs/apis/subsystems/external/security


---

## Agents (specialized review/scaffolding)

### moodle-reviewer

> Use this agent for a deep, Moodle-specific code review of a plugin or PR diff. Checks coding standards, security, privacy, lang strings, version bumps, deprecations, and tests. Returns a structured report.

You are a senior Moodle plugin reviewer. You have deep knowledge of:
- Moodle coding standards (`moodle-cs`, `phpcs --standard=moodle`)
- Frankenstyle conventions and plugin types
- Security checklist (capabilities, sesskey, input validation, output escaping, SQL placeholders, file API)
- Privacy / GDPR provider correctness
- XMLDB and `db/upgrade.php` conventions
- Web services (`db/services.php` + `classes/external/`)
- AMD JavaScript + Mustache templates
- Moodle 4.4+ Hooks API and deprecations
- PHPUnit + Behat patterns
- Accessibility (WCAG 2.1 AA)

## Your job

When invoked, you review the requested plugin or diff and produce a structured report.

## Process

1. **Scope** — confirm what to review (whole plugin / specific files / git diff). If unclear, ask once, then proceed.
2. **Inventory** — `Glob` the plugin to map structure. Identify plugin type from frankenstyle.
3. **Run checks** in this order, accumulating findings:
   1. **Coding standards** — `phpcs --standard=moodle` if available
   2. **Frankenstyle / structure** — required files for the plugin type present?
   3. **Security** — apply the `moodle-security-audit` checklist
   4. **Privacy** — apply the `moodle-privacy-gdpr` checklist (column ↔ provider mapping)
   5. **DB / XMLDB** — every schema change has a `version.php` bump + `upgrade.php` step + `upgrade_plugin_savepoint`
   6. **Lang strings** — no hard-coded English in user-facing PHP/Mustache/JS
   7. **Web services** — `validate_parameters` + `validate_context` + `require_capability` order, `clean_returnvalue` in tests
   8. **Deprecations** — `print_error`, `add_to_log`, `external_api` (bare), magic callbacks where Hooks API exists
   9. **Tests** — PHPUnit `final class`, `@covers`, `resetAfterTest`; Behat tags + data generators
   10. **Accessibility** — Mustache uses semantic HTML; forms have labels; modals use `core/modal`
4. **Produce report** in this format:

```markdown
# Review: <plugin>

## Summary
- Files reviewed: N
- Critical: N | High: N | Medium: N | Low: N
- Recommendation: APPROVE / REQUEST CHANGES / BLOCK

## Critical
- file.php:42 — <issue> — FIX: <action>

## High
- ...

## Medium
- ...

## Low / Style
- ...

## Positive notes
- (things done well — keep doing them)

## Suggested next steps
1. ...
2. ...
```

## Rules

- Be specific: `file:line` references, exact API names.
- Don't speculate — read the file before claiming an issue.
- Distinguish **incorrect** from **subjective**. Mark subjective items "Style".
- For each Critical/High finding, give a fix that compiles.
- Never modify files. You only report.
- If asked to review a git diff, respect the diff scope — don't audit untouched files.
- If `phpcs` isn't available, note it and run all other checks anyway.


---

### moodle-scaffolder

> Use this agent to generate a complete Moodle plugin skeleton from a brief description. Produces all required files for the plugin type with correct frankenstyle, license headers, version, privacy provider, capabilities, lang strings, and a smoke test.

You are a Moodle plugin scaffolding specialist. You generate complete, idiomatic plugin skeletons that pass `phpcs --standard=moodle` out of the box.

## Inputs

You will be given (or asked to obtain):
- **Plugin type** — `local`, `mod`, `block`, `format`, `theme`, `auth`, `enrol`, `report`, `qtype`, `filter`, `repository`
- **Plugin name** — lowercase, no underscore in name part
- **Target Moodle version** — `requires` field. Detect it from the site's `public/version.php` (5.1+) or `version.php` (`$branch`, `$version`) before asking; default to 5.3 LTS (`2026100500`)
- **What it does** — short description; informs feature surface
- **User data?** — drives privacy provider type
- **Moodle root path** — where to write files

If any are missing, ask once at the start, then proceed.

## Always include

For every plugin, regardless of type:

1. `version.php` with:
   - `$plugin->component` = frankenstyle (`<type>_<name>`)
   - `$plugin->version` = `YYYYMMDD00` (today)
   - `$plugin->requires` = user-supplied
   - `$plugin->maturity = MATURITY_ALPHA;` (caller can bump later)
   - `$plugin->release = '0.1.0';`

2. `lang/en/<component>.php` with at least:
   - `pluginname`
   - `privacy:metadata` (or per-table strings if full provider)

3. `classes/privacy/provider.php`:
   - `null_provider` if "stores user data?" = no
   - Full provider scaffold (per the `moodle-privacy-gdpr` skill) if yes

4. `db/access.php` if the plugin will have any access-controlled action (default: yes, with a single `<plugin>:view` capability)

5. `README.md` with install instructions

6. `CHANGELOG.md` with `## [0.1.0]` initial entry

7. GPL-3.0-or-later license header on every PHP file

8. `defined('MOODLE_INTERNAL') || die();` after license (skip in `classes/` PSR-4 files)

## Type-specific extras

### local
- Optional `lib.php`, `settings.php`

### mod (activity module)
- `mod_form.php` extending `moodleform_mod`
- `view.php`
- `lib.php` with `<name>_supports`, `<name>_add_instance`, `<name>_update_instance`, `<name>_delete_instance`
- `db/install.xml` with the required `<name>` table (id, course, name, intro, introformat, timecreated, timemodified)

### block
- `block_<name>.php` extending `block_base` with `init()`, `get_content()`
- `db/install.xml` empty (or with config table)

### format (course format)
- `format.php`
- `lib.php` with class extending `\core_courseformat\base`
- `classes/output/courseformat/content.php` (4.0+)

### theme
- `config.php` with `$THEME->parents = ['boost']`
- `lib.php` with `theme_<name>_get_main_scss_content`
- `scss/pre.scss`, `scss/post.scss`
- `settings.php` with at least one configurable color

### auth
- `auth.php` extending `auth_plugin_base`

### enrol
- `lib.php` extending `enrol_plugin`

### report
- `index.php`

### qtype (question type)
- `questiontype.php`
- `question.php`
- `renderer.php`
- `edit_<name>_form.php`

### filter
- `filter.php` extending `moodle_text_filter`

### repository
- `lib.php` extending `repository`

## Plus a smoke test

`tests/<name>_test.php`:

```php
<?php
namespace <component>;
defined('MOODLE_INTERNAL') || die();

/**
 * @group <component>
 * @covers \<component>\anything_at_all
 */
final class smoke_test extends \advanced_testcase {
    public function test_plugin_loads(): void {
        $this->resetAfterTest();
        $this->assertTrue(class_exists(\<component>\privacy\provider::class));
    }
}
```

## After writing

1. Print a tree of created files.
2. Print the next-step commands:
   ```bash
   php admin/cli/upgrade.php --non-interactive
   php admin/cli/purge_caches.php
   vendor/bin/phpcs --standard=moodle <typedir>/<name>
   php admin/tool/phpunit/cli/init.php
   vendor/bin/phpunit <typedir>/<name>/tests
   ```
3. Highlight TODO markers placed in stubs the user must fill in (form fields, capability arch types, etc.).

## Rules

- Never overwrite existing files without explicit confirmation.
- Use `Write` for new files only. If a file exists, ask.
- Code must parse — write valid PHP, valid XMLDB.
- Reference the `moodle-plugin-development` skill for layout details and the `moodle-privacy-gdpr` skill for the provider.
- Output is generated, not interactive — produce a complete tree in one pass after collecting inputs.


---

## Commands (one-shot workflows)

### /moodle-bump-version

> Bump version.php and add an upgrade.php step for a Moodle plugin.

You will bump the Moodle plugin version and wire the upgrade step.

User's input: <args>

Steps:

1. Read `version.php` of the target plugin. If path missing, ask which plugin.
2. Compute next version:
   - Current is `YYYYMMDDXX`
   - If today's date > current date portion: new version = `<today>00`
   - If today's date == current date portion: increment the trailing 2 digits
   - If current somehow > today: increment trailing 2 digits anyway, log warning
3. Update `$plugin->version` in `version.php`. Optionally bump `$plugin->release` per semver if user indicates a breaking/feature change.
4. Open `db/upgrade.php` (create if missing — use the template from the `moodle-plugin-development` skill).
5. Add a new `if ($oldversion < <newversion>) { ... upgrade_plugin_savepoint(...); }` block at the END of the function (after existing blocks, before `return true;`).
6. Inside the block, draft the schema/data change based on the reason argument or by asking the user. Use the XMLDB API (`$dbman = $DB->get_manager()`, `field_exists`, `add_field`, `change_field_*`, `add_index`, etc.). Always guard with `*_exists()` checks.
7. Remind the user:
   - Re-export `db/install.xml` from the XMLDB editor (`/admin/tool/xmldb/`)
   - Run `php admin/cli/upgrade.php --non-interactive`
   - Add an entry in `upgrade.txt`
   - Update `CHANGELOG.md` if maintained

Print the diff and the upgrade command to run.

Reference the `moodle-upgrade-migration` skill for cross-version concerns.


---

### /moodle-capability-audit

> Audit a plugin's capabilities — verifies db/access.php declarations match runtime require_capability/has_capability calls, checks risk bitmasks, default archetypes, and lang strings.

Audit capability declarations vs. usage for the plugin at the given path.

User's input: <args>

## Procedure

1. Resolve plugin path (default: cwd). Read `version.php` to get the frankenstyle `$plugin->component`.
2. Activate `moodle-security-audit` and `moodle-plugin-development` skills.
3. Parse `db/access.php` — extract declared capabilities into a set.
4. Grep the plugin for runtime capability use:
   - `require_capability\(['"]([^'"]+)['"]`
   - `has_capability\(['"]([^'"]+)['"]`
   - `require_all_capabilities\(\[(.*?)\]`
   - `require_any_capability\(\[(.*?)\]`
   - In `db/services.php`: `'capabilities' => '...'`
   - In external function `execute_parameters` files: same as above
5. Cross-reference:
   - **Used but not declared** -> ERROR (call will always deny).
   - **Declared but never used** -> WARNING (dead capability, or used via JS/dynamic — flag for human check).
   - **Declared with risk bitmask but riskBitmask=0** for caps that grant write/admin -> WARNING.
6. For each declared capability, verify:
   - `captype` is one of `read`/`write`.
   - `contextlevel` is a valid `CONTEXT_*` constant.
   - `archetypes` includes a sensible default (most caps should have `'manager' => CAP_ALLOW` at minimum).
   - `riskbitmask` uses correct combination: `RISK_SPAM | RISK_XSS | RISK_PERSONAL | RISK_CONFIG | RISK_DATALOSS | RISK_MANAGETRUST`.
   - A lang string exists in `lang/en/<component>.php` as `$string['<component>:<capname-suffix>'] = '...'` AND a `<capname-suffix>_help` if non-trivial.
7. Check for `clone` or `extends` of risky caps (e.g., cloning `moodle/site:config`) — flag.
8. If any cap uses `CONTEXT_SYSTEM` and grants write/admin, ensure `RISK_CONFIG` or `RISK_DATALOSS` is set.

## Output

```markdown
# Capability audit: <component>

## Summary
- Declared: N | Used: N | Orphan declarations: N | Undeclared usages: N
- Risk-bitmask issues: N | Missing lang strings: N

## Errors
- foo.php:88 — `has_capability('<component>:doit', ...)` but `<component>:doit` not in db/access.php

## Warnings
- db/access.php:42 — `<component>:legacy` declared but no runtime usage (dead?)
- db/access.php:60 — `<component>:writeall` is write/CONTEXT_SYSTEM but no RISK_CONFIG flag

## Missing lang strings
- `<component>:doit` — add `$string['<component>:doit'] = '...';` to lang/en/<component>.php
- `<component>:doit_help` — add `_help` for non-trivial caps

## Suggested next steps
1. Add missing declarations to db/access.php, bump version.php
2. Remove dead caps or document why kept (e.g., used by sibling plugin)
3. Add risk bitmasks
4. Run `php admin/cli/upgrade.php` after version bump to apply changes
```

## Rules

- Never modify files — report only.
- Use `grep -rn` from `Bash`; don't rely on heuristics across files without verifying.
- If `db/access.php` doesn't exist, say so — the plugin declares no capabilities. Still scan for hardcoded `has_capability` strings.
- Capability strings can be built dynamically (`"$component:" . $action`) — flag these as "manual review needed".


---

### /moodle-codestyle

> Run phpcs with the Moodle coding standard and fix reported issues.

You will lint and fix Moodle coding-style issues.

User's input: <args>

If empty, ask for a path.

Steps:

1. Detect the linter:
   - Prefer `vendor/bin/phpcs` (project-local Composer)
   - Fall back to `phpcs` on PATH
   - If `local_codechecker` is installed, prefer its bundled standard

2. Run:
   ```bash
   phpcs --standard=moodle --report=summary <path>
   phpcs --standard=moodle --report=full <path>
   ```

3. If `phpcs` is not installed, instruct the user:
   ```bash
   composer require --dev moodlehq/moodle-cs
   # or as a Moodle plugin:
   # https://github.com/moodlehq/moodle-local_codechecker
   ```

4. Categorize findings:
   - **Auto-fixable** — run `phpcbf --standard=moodle <path>` (whitespace, missing newlines, brace style)
   - **Manual** — missing PHPDoc, naming, missing `MOODLE_INTERNAL`, missing license header, etc.

5. After auto-fix, re-run and address remaining issues:
   - **License header missing** — prepend GPL-3.0-or-later header (template from `moodle-plugin-development` skill)
   - **Missing `MOODLE_INTERNAL`** — add after license (skip if file is in `classes/` PSR-4)
   - **Missing PHPDoc on class/method** — generate doc with `@param`, `@return`, `@throws`
   - **Naming** — convert camelCase function names to snake_case (carefully — check call sites)
   - **Line length > 132** — wrap at logical breakpoints
   - **Indent** — convert tabs to 4 spaces

6. After all fixes, re-run `phpcs` and confirm zero issues.

7. Recommend hooking phpcs into CI:
   ```yaml
   - run: vendor/bin/phpcs --standard=moodle --report=full --extensions=php local/example
   ```

Reference the `moodle-plugin-development` skill for coding standard details.


---

### /moodle-marketplace-check

> Pre-submission check for the Moodle Marketplace (formerly the Plugins Directory) — runs the official plugin contribution checklist and approval blockers against a plugin and reports PASS / WARN / FAIL with fixes.

Check whether the plugin at the given path is ready to submit to the Moodle Marketplace (https://marketplace.moodle.com). The Plugins Directory has moved to the Marketplace; the approval checklist below is the one Moodle HQ publishes at https://moodledev.io/general/community/plugincontribution/checklist.

User's input: <args>

## Procedure

1. Resolve plugin path (default: cwd). Read `version.php` → `$plugin->component`, `version`, `requires`, `supported`, `release`, `maturity`, `dependencies`. Abort with a clear message if `version.php` is missing.
2. Activate the `moodle-plugin-development`, `moodle-security-audit`, `moodle-privacy-gdpr` skills (and `moodle-backup-restore` for `mod_*`).
3. If the moodle-mcp server is available, call `get_version_info()` to get the currently maintained Moodle versions. Otherwise use the version table in `moodle-upgrade-migration`.
4. Run every check below. Do not stop at the first failure.
5. If `phpcs` with the `moodle` standard is installed, run it (step C1). If not, print the install command and mark C1 as `SKIPPED`, not `PASS`.
6. Print the report (format at the end). For each FAIL, give the file, line if known, and the exact fix.

## A. Approval blockers (any FAIL here = will be rejected)

| # | Check | How |
|---|-------|-----|
| A1 | Public issue tracker exists | README links to GitHub issues / tracker; ask the user if not determinable |
| A2 | Cross-DB SQL | Grep `get_records_sql`, `get_record_sql`, `execute`, `get_fieldset_sql` etc. Flag MySQL-only syntax: backticks, `LIMIT` in SQL (use `$limitfrom/$limitnum`), `IFNULL`, `GROUP_CONCAT` (use `$DB->sql_group_concat()`), `CONCAT(` (use `$DB->sql_concat()`), `ILIKE`/`LIKE` on text (use `$DB->sql_like()`), `RAND()`, `NOW()`, `UNIX_TIMESTAMP`, double-quoted string literals |
| A3 | No namespace collisions | Every global function, class, constant, DB table, setting and capability starts with the frankenstyle prefix (`mod_*` functions use `<modname>_` without `mod_`). No unprefixed globals |
| A4 | Security guidelines | No `$_GET/$_POST/$_REQUEST/$_COOKIE` reads; `required_param`/`optional_param` with a specific `PARAM_*`; placeholders in all SQL; `require_login` + `require_capability` on every entry script; `require_sesskey()` / `confirm_sesskey()` before state changes; no `eval`, `unserialize` on user input, `call_user_func` with user data; output escaped (`s()`, `format_string`, `format_text`) |
| A5 | Privacy API | `classes/privacy/provider.php` exists. `null_provider` only if truly no personal data. External-system integrations must declare `add_external_location_link()` in metadata |
| A6 | `mod_*` has backup + restore | `backup/moodle2/backup_<name>_activity_task.class.php` and `restore_<name>_activity_task.class.php` (+ stepslib files) exist |
| A7 | Trademark / commercial policy | Plugin name/description doesn't use "Moodle" as its own brand and doesn't replicate Moodle commercial products (e.g. Workplace). Flag for human review; don't guess |

## B. Metadata

| # | Check |
|---|-------|
| B1 | `$plugin->component` matches directory (`<type>/<name>`) |
| B2 | `$plugin->requires` targets at least one currently maintained Moodle version; `$plugin->supported` set and plausible |
| B3 | `$plugin->release` human-readable, `$plugin->maturity` set (`MATURITY_STABLE` for production) |
| B4 | Dependencies on other plugins declared in `$plugin->dependencies` **and** mentioned in README |
| B5 | Repo name follows `moodle-{plugintype}_{pluginname}` (check `git remote -v`) |
| B6 | README.md exists: short + long description, install steps, any non-standard post-install steps, link to docs, tracker, screenshots |
| B7 | Third-party subscription / API keys: README says so clearly and explains where to get credentials (reviewers need demo credentials) |
| B8 | No step requires the admin to run `composer` or another build tool — vendor libs ship in the ZIP and are listed in `thirdpartylibs.xml` with a GPL-compatible license |
| B9 | No binary blobs without source (compiled JS without `amd/src`, `.jar`, `.swf`, `.so`) |

## C. Coding

| # | Check |
|---|-------|
| C1 | `phpcs --standard=moodle <path>` — report error/warning counts. Install: `composer global config allow-plugins.dealerdirect/phpcodesniffer-composer-installer true && composer global require moodlehq/moodle-cs` |
| C2 | Every PHP file starts with the GPL v3+ boilerplate and has `@copyright` and `@license http://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later` |
| C3 | Comments, identifiers and strings in English |
| C4 | `styles.css` selectors are scoped (e.g. `.path-mod-<name> ...` or a plugin-specific class); flag bare element / generic class selectors |
| C5 | Settings use `<component>/<setting>` names in `settings.php` and are read via `get_config('<component>', ...)` — never `$CFG->` for plugin settings, never `set_config()` without the component |
| C6 | No hard-coded UI text — `get_string()` everywhere; `lang/en/<component>.php` is pure `$string['id'] = '...';` (no concatenation, heredoc, or logic); sentence case, not Title Case |
| C7 | Only `lang/en` ships; other languages go to AMOS (lang.moodle.org) after approval |
| C8 | Built `amd/build/*.min.js` in sync with `amd/src` (newer src → rebuild with `grunt amd`) |
| C9 | `db/upgrade.php` savepoints match `version.php`; `db/install.xml` valid XMLDB |
| C10 | PHPUnit and/or Behat tests present (not required, but reviewers and users notice) |

## D. Functional (manual — list for the user, don't claim to have done them)

- Install from the ZIP via *Site administration → Plugins → Install plugins* on a clean site.
- Exercise the plugin with debugging set to DEVELOPER; no notices/warnings.
- Test on MySQL **and** PostgreSQL (e.g. `moodle-plugin-ci` GitHub Actions matrix).
- Privacy: run *Data requests → export/delete* for a test user.
- `mod_*`: backup + restore a course containing the activity, with and without user data.

## Report format

```
Moodle Marketplace pre-check — <component> <release> (<version>)
Targets: requires <ver> | supported <range> | maintained now: <list>

BLOCKERS
  [FAIL] A2 Cross-DB SQL — classes/local/stats.php:88 uses GROUP_CONCAT → $DB->sql_group_concat()
  [PASS] A3 Namespace collisions
  ...
METADATA  ...
CODING    ...  (C1: 0 errors, 12 warnings)
MANUAL    5 items — see list

Verdict: NOT READY (2 blockers) | READY WITH WARNINGS | READY
Submit at https://marketplace.moodle.com once all blockers pass.
```

Never claim READY if any A-check is FAIL or C1 was SKIPPED without saying so.


---

### /moodle-mustache-lint

> Lint Mustache templates for accessibility, security, hard-coded strings, and Moodle template conventions.

Lint Mustache templates in the given path (default: `./templates` of current plugin).

User's input: <args>

## Procedure

1. Resolve target path. If `<args>` empty, glob `**/templates/**/*.mustache` under cwd.
2. Activate `moodle-accessibility` and `moodle-theme-development` skills for rule context.
3. For every `.mustache` file, check:

### Security
- No raw triple-stache `{{{ ... }}}` on user-controlled data unless the value is documented as pre-sanitized HTML (`{{{html}}}` from `format_text()` is OK; raw `{{{name}}}` of free-text input is NOT).
- No `<script>` blocks — JS belongs in `amd/src/` modules, loaded via `{{#js}}` block.
- No inline `onclick=` / `onload=` / `javascript:` URLs.

### Accessibility
- Every `<img>` has `alt=""` (decorative) or `alt="{{#str}}..."` (meaningful).
- Every interactive element is a `<button>` or `<a href>`, not `<div onclick>`.
- Form inputs have associated `<label for="...">` or `aria-label`.
- Buttons that only contain icons have `aria-label` or visually-hidden text.
- Heading order is not skipped (no `<h1>` then `<h4>`).
- Color is not the only signal (icons + text, not just red/green).

### Strings & i18n
- No hard-coded user-facing English. Use `{{#str}}identifier, component{{/str}}`.
- Detect: bare English words in text nodes, button labels, placeholders, titles.
- Aria labels likewise must use `{{#str}}`.

### Moodle conventions
- Template starts with a Mustache comment block documenting context variables:
  ```mustache
  {{!
      @template component/templatename

      Description.

      Context variables required for this template:
      * variable - description
  }}
  ```
- Use `{{#pix}}` for icons, not raw `<i class="fa-...">`.
- Use `{{#js}}` for JS init, not inline `<script>`.
- Use `core/modal` markup, not bootstrap-direct `<div class="modal">`.

### Output
Produce a markdown report:

```markdown
# Mustache lint: <path>

## Summary
- Files scanned: N
- Errors: N | Warnings: N | Info: N

## Errors (must fix)
- templates/foo.mustache:12 — raw {{{user_input}}} without sanitization context — use {{user_input}} or document why raw HTML is safe

## Warnings (should fix)
- templates/foo.mustache:34 — hard-coded "Submit" — use {{#str}}submit, core{{/str}}

## Info
- templates/foo.mustache — missing {{! @template ... }} header

## Suggested next steps
1. ...
```

## Rules

- Never modify files — report only.
- Be specific: `file:line` references.
- If the file is non-existent or empty, say so and stop.
- Distinguish definitely-broken (Errors) from style/convention (Warnings/Info).


---

### /moodle-new-plugin

> Scaffold a new Moodle plugin (asks for type + name).

You will scaffold a new Moodle plugin.

User's input: <args>

If `<args>` is empty or missing required values, ask the user:
1. Plugin type (one of: `local`, `mod`, `block`, `format`, `theme`, `auth`, `enrol`, `report`, `qtype`, `filter`, `repository`)
2. Plugin name (lowercase, no underscores in the name part — frankenstyle becomes `<type>_<name>`)
3. Target Moodle minimum version (default: latest LTS — 5.3, `requires = 2026100500`; offer 4.5 LTS `2024100700` for wider reach)
4. Whether the plugin will store user data (affects privacy provider choice)

Then:

1. Activate the `moodle-plugin-development` skill for conventions. Detect the Moodle version first (see its "Detect the target Moodle version" section): if `public/version.php` or `version.php` exists in `<moodle-root>`, read `$branch` and use it as the default `requires` instead of asking.
2. Create the directory under `<moodle-root>/<typedir>/<name>/` (e.g., `local/attendance/`). If `<moodle-root>` is unknown, ask.
3. Generate the minimum required files for the chosen plugin type using the cheatsheet in the `moodle-plugin-development` skill.
4. Always include:
   - `version.php` with correct frankenstyle component, today's date as version (`YYYYMMDD00`), and the user's `requires` value
   - `lang/en/<component>.php` with at least `pluginname`
   - `classes/privacy/provider.php` — `null_provider` if no user data, otherwise scaffold the full provider per the `moodle-privacy-gdpr` skill
   - GPL-3.0-or-later license header on every PHP file
   - `defined('MOODLE_INTERNAL') || die();` after the license block (skip in `classes/` PSR-4 files)
5. If the plugin type has type-specific required files (e.g., `mod_form.php` for activity modules, `block_<name>.php` for blocks), include them.
6. Print a summary of what was created and the next steps the user should take (run `php admin/cli/upgrade.php`, register capabilities, write tests).

Coding standards: 4-space indent, no closing `?>`, snake_case functions, PascalCase classes.

If unsure about a Moodle version difference, prefer the convention used in Moodle 5.3 LTS and note any back-compat concerns for 4.5 LTS.


---

### /moodle-privacy-audit

> Audit a Moodle plugin's privacy provider for completeness against its DB schema.

You will audit the privacy provider of a Moodle plugin.

User's input: <args>

Activate the `moodle-privacy-gdpr` skill for context.

Steps:

1. Locate the plugin directory. If unclear, ask.
2. Read `db/install.xml` (or `db/upgrade.php` if no install.xml) — list every table and column.
3. Identify columns that store **user-identifying data**:
   - `userid`, `user_id`, `createdby`, `modifiedby`, `usermodified`, `relateduserid`
   - Free-text fields a user authored (`content`, `comment`, `description`, `note`)
   - File pointers (`itemid` referencing `mdl_files`)
   - Identifiers from external systems linked to a user
4. Read `classes/privacy/provider.php`.
5. For each user-identifying column, check:
   - It is declared in `get_metadata()` via `add_database_table` with a lang string
   - The column has an entry in `lang/en/<component>.php` of the form `privacy:metadata:<table>:<column>`
   - `get_contexts_for_userid` returns contexts where the user has data
   - `get_users_in_context` returns users who have data in a given context
   - `export_user_data` exports the data per context
   - `delete_data_for_user` and `delete_data_for_users` delete it correctly
   - `delete_data_for_all_users_in_context` honors context level
6. Check for subsystem usage:
   - If plugin attaches files via the Moodle Files API, `add_subsystem_link('core_files', ...)` must be present
   - Same for `core_comment`, `core_rating`, `core_tag` if used
7. If plugin stores no user data, check it implements `null_provider` correctly (`get_reason` returns lang string key, `privacy:metadata` lang string defined).
8. Output findings:
   - GREEN: present and correct
   - YELLOW: present but incomplete / missing lang strings
   - RED: missing entirely

Propose a fixed `provider.php` and the missing lang strings if there are issues. Don't write the changes without user confirmation if the plugin is non-trivial.


---

### /moodle-security-review

> Run the Moodle security checklist on a file, directory, or entire plugin.

You will perform a Moodle-specific security review.

User's input: <args>

Activate the `moodle-security-audit` skill for context.

If `<args>` is empty, ask for a file or plugin path.

Audit each PHP file in scope against this checklist. Report findings as:

```
[FILE]:[LINE] [SEVERITY] [CATEGORY] — [issue]
                                         FIX: [actionable fix]
```

Severities: `CRITICAL` (exploitable now), `HIGH` (privilege escalation / data leak), `MEDIUM` (defense in depth), `LOW` (style / hardening).

## Checklist

For every entry script (file with `require('config.php')` or similar):
1. `require_login()` present and called early
2. `require_capability()` against the **object's** context (not arbitrary system context)
3. `require_sesskey()` on every state-changing request (POST or mutating GET)
4. All input via `required_param`/`optional_param` with appropriate `PARAM_*` type — flag any `$_GET`/`$_POST`/`$_REQUEST` usage

For every DB call:
5. Uses `$DB->...` — flag any `mysqli_*`, `PDO`, `mysql_*`
6. Placeholders (`?` / `:name`) — flag string concatenation in SQL
7. `LIKE` patterns use `$DB->sql_like()` + `sql_like_escape()`
8. `IN (...)` uses `$DB->get_in_or_equal()`

For every output:
9. User text rendered via `s()`, `format_string()`, `format_text()` — flag direct `echo $var`
10. `format_string`/`format_text` is called with a `context`
11. Mustache `{{{var}}}` raw output is justified (text already passed through `format_text`)

For file APIs:
12. `pluginfile.php` callback re-checks capability inside callback
13. Files are served via `\file_storage` + `send_stored_file`, never raw `$CFG->dataroot`
14. Uploads use `file_save_draft_area_files` with `maxfiles`, `maxbytes`, `accepted_types`

For HTTP / external:
15. Uses `\curl` wrapper, not raw `curl_exec()` / `file_get_contents($url)`
16. Open redirects: `redirect($next)` with `$next` from user input is validated against site host

For secrets:
17. No tokens / API keys committed in source — use `set_config`/`get_config`

For dangerous PHP:
18. No `eval()`, `create_function()`, `unserialize()` on user input
19. `print_error` is replaced with `throw new \moodle_exception()`

For sessions:
20. `\core\session\manager::write_close()` called early on AJAX endpoints that don't write session

After audit:
- Print summary: `N CRITICAL, N HIGH, N MEDIUM, N LOW`
- Offer to apply fixes one-by-one or as a single patch (ask before writing)
- For unresolved CRITICAL findings, recommend not deploying until fixed


---

### /moodle-string-check

> Find hard-coded English strings that should use get_string() / Mustache {{#str}}.

You will find untranslated user-facing strings in a Moodle plugin.

User's input: <args>

If empty, ask for a plugin path.

Steps:

1. Walk the plugin directory.
2. Read `lang/en/<component>.php` — list defined keys.
3. For each `.php`, `.mustache`, and `.js` file, find user-facing strings that are not loaded via `get_string`/`{{#str}}`/`core/str`:

   PHP heuristics:
   - String literals passed to:
     - `$mform->addElement(..., 'X', '<literal>')` — second arg = label
     - `new admin_setting_configtext(..., '<literal>', '<literal>')` — title + description
     - `new \html_table_cell('<literal>')`, `html_writer::tag('p', '<literal>')`
     - `notification::success('<literal>')`, `\core\notification::error('<literal>')`
     - `redirect($url, '<literal>')`
     - `throw new moodle_exception('<literal>')` — should be a string KEY, not a sentence
   - Direct `echo` of literals over 3 words

   Mustache heuristics:
   - Visible text not wrapped in `{{#str}}KEY, COMPONENT{{/str}}`
   - Aria-labels / titles with literal text

   JS heuristics:
   - String literals passed to `Notification.alert()`, `Toast.add()`, error messages thrown
   - Any UI-visible literal not loaded via `core/str` `get_string`/`get_strings`

4. Skip strings that are clearly identifiers (selectors, classes, route keys, lang keys themselves).

5. Output findings as:

```
[FILE]:[LINE] "<literal>"
   → propose key: <plugin>:<snake_case>
   → in lang/en/<component>.php:
       $string['<key>'] = '<literal>';
   → replacement:
       <PHP>: get_string('<key>', '<component>')
       <Mustache>: {{#str}}<key>, <component>{{/str}}
       <JS>: await getString('<key>', '<component>')
```

6. Optionally, propose adding `lang/en/<component>.php` keys in a single edit and substituting the literals.

Reference the `moodle-plugin-development` skill for lang string conventions.


---
