<!-- moodle-dev:begin -->
# Moodle development (moodle-dev)

This project contains Moodle code. Before working on a Moodle task, read the matching
file under `.moodle-dev/` and follow it. Prefer it over general PHP habits.

## Hard rules

- 4-space indent, no closing `?>`, snake_case functions, PascalCase classes, frankenstyle prefixes everywhere
- Every PHP file: GPL-3.0-or-later header; `defined('MOODLE_INTERNAL') || die();` except PSR-4 `classes/` files
- Every schema change: bump `version.php` + `db/upgrade.php` step with `upgrade_plugin_savepoint()`
- Never hard-code user-facing English: use `get_string()` + `lang/en/<component>.php`
- Every entry script: `require_login()` + `require_capability()`; `require_sesskey()` before state changes
- Input via `required_param()`/`optional_param()` with a specific `PARAM_*`; SQL via `$DB` with placeholders only
- Every plugin ships `classes/privacy/provider.php` (`null_provider` if no personal data) — even web-service-only plugins
- PHPDoc on every class, method and function; no blank line after an opening `{`
- Default target: Moodle 5.3 LTS (`$plugin->requires = 2026100500`); 4.5 LTS (`2024100700`) for wider reach

## Skills — read the file when the task matches

- `.moodle-dev/skills/moodle-accessibility.md` — Use when ensuring Moodle plugin UI meets WCAG 2.1 AA — semantic HTML in Mustache, ARIA via core helpers, keyboard navigation, color contrast in SCSS, focus management in modals, screen reader testing, and Pa11y/axe automation.
- `.moodle-dev/skills/moodle-ai-subsystem.md` — Use when building on Moodle's AI subsystem (core_ai, 4.5+) — writing aiprovider_* or aiplacement_* plugins, calling \core_ai\aiactions\* (generate_text, generate_image, summarise_text, explain_text) via \core_ai\manager::process_action(), process_<action> classes, provider instances and action settings, rate limits, AI policy acceptance, ai_action_register logging, privacy, and 4.5 → 5.3 changes (Anthropic provider, report_aiusage).
- `.moodle-dev/skills/moodle-amd-javascript.md` — Use when writing JavaScript for Moodle — AMD modules, ES6 source, grunt build, RequireJS loading, core/ajax + core/str + core/templates + core/modal + core/notification, Mustache template hydration, and AMD unit tests.
- `.moodle-dev/skills/moodle-backup-restore.md` — Use when adding or fixing Moodle backup/restore support in a plugin — backup/moodle2/ tasks and stepslib files, backup_nested_element, set_source_table, annotate_ids, annotate_files, userinfo, restore_path_element, process_* methods, apply_activity_instance, set_mapping, get_mappingid, add_related_files, encode_content_links, decode rules, restore log rules, backup_local_plugin, block/qtype/format backup, and backup_controller/restore_controller tests.
- `.moodle-dev/skills/moodle-behat-testing.md` — Use when writing or running Behat acceptance tests for Moodle plugins. Covers feature files, custom step definitions, tags, data generators in Background, JavaScript scenarios, and Selenium/Chromedriver setup.
- `.moodle-dev/skills/moodle-events-logging.md` — Use when defining, triggering, observing or testing Moodle events (Events API 2) — classes/event/, \core\event\base, init() crud/edulevel/objecttable, course_module_viewed, add_record_snapshot, trigger(), db/events.php observers, logstore_standard, get_log_manager/sql_reader, redirectEvents() sinks, and log privacy.
- `.moodle-dev/skills/moodle-forms.md` — Use when building or debugging Moodle forms — moodleform subclasses, definition()/validation(), set_data/get_data/is_cancelled, setType PARAM_ cleaning, addRule, editor/filemanager with file_prepare_standard_editor, autocomplete, date selectors, repeat_elements, hideIf/disabledIf, dynamic_form with core_form/modalform or core_form/dynamicform, mod_form.php (moodleform_mod), and testing forms with mock_submit or Behat.
- `.moodle-dev/skills/moodle-hooks-api.md` — Use when implementing or migrating to the Moodle 4.4+ Hooks API. Covers hook class authoring (db/hooks.php), callback registration, dispatching, replacing legacy magic callbacks (extend_navigation, before_http_headers, etc.), and testing hook listeners.
- `.moodle-dev/skills/moodle-mobile-app.md` — Use when integrating a Moodle plugin with the Moodle Mobile app — db/mobile.php remote templates, Ionic/Angular components delivered server-side, mobile.php view types, addons, push notifications, and offline support.
- `.moodle-dev/skills/moodle-performance.md` — Use when optimizing Moodle plugin performance — MUC caching definitions, query optimization, recordsets vs records, ad-hoc and scheduled tasks, lazy loading, OPcache, query log analysis, $PERF, and performance debug toolbar.
- `.moodle-dev/skills/moodle-phpunit-testing.md` — Use when writing, running, or debugging PHPUnit tests for Moodle plugins or core. Covers advanced_testcase, resetAfterTest, data generators, mocking $DB, testing events/tasks/external functions, and CLI invocation.
- `.moodle-dev/skills/moodle-plugin-development.md` — Use when creating, modifying, upgrading, or reviewing Moodle plugins (local, mod, block, format, theme, auth, enrol, report, qtype, filter, repository) - covers version.php, db/install.xml + upgrade.php, db/access.php capabilities, db/services.php web services, lang strings, classes/ PSR-4 autoloading, lib.php hooks, settings.php, privacy provider, and Moodle coding standards.
- `.moodle-dev/skills/moodle-privacy-gdpr.md` — Use when implementing or reviewing the Moodle privacy provider (GDPR) — null_provider vs request\plugin\provider, get_metadata, export_user_data, delete_data_for_user_in_context, delete_data_for_users, get_contexts_for_userid, get_users_in_context, subsystem links, and core_userlist_provider.
- `.moodle-dev/skills/moodle-react-design-system.md` — Use when building React/TypeScript UI in Moodle 5.2+ — js/esm/src TSX components, @moodle/lms import map, {{#react}} Mustache helper, react_autoinit, html_writer::react_component, react_component_renderable, @moodlehq/design-system components and --mds-* tokens, FloatingUI, grunt esm/react builds, core/esm! AMD shims, React Profiler, Jest tests, theme overrides/swizzle, Boost colour modes (data-bs-theme).
- `.moodle-dev/skills/moodle-report-builder.md` — Use when building Moodle Report builder (core_reportbuilder) reports — system reports (system_report, system_report_factory::create), custom report sources (datasource), entities, columns, filters, conditions, joins/table aliases, row actions, can_view() permissions, default columns/conditions, core_reportbuilder_testcase/generator tests, Behat steps, or migrating table_sql/flexible_table to system reports.
- `.moodle-dev/skills/moodle-routing-rest-api.md` — Use when building Moodle Routing Engine routes or the REST API v2 — #[route] attribute, classes/route/api, route\controller, route\shim, /api/rest/v2, r.php, routerconfigured, path_parameter/query_parameter/header_object, payload_response, OpenAPI/Swagger, #[scopeset], #[unscoped_resource], OAuth2 server, personal access tokens, route_testcase, \core\di injection.
- `.moodle-dev/skills/moodle-security-audit.md` — Use when reviewing or hardening Moodle plugin code for security — capability checks, sesskey CSRF, input validation, SQL injection, XSS, file serving, SSRF, IDOR, secrets handling, and Moodle's specific anti-patterns.
- `.moodle-dev/skills/moodle-theme-development.md` — Use when developing Moodle themes — Boost child themes, theme/yourtheme/config.php, SCSS pre/post hooks, layouts, Mustache template overrides, theme settings, $OUTPUT renderer overrides, and theme designer mode.
- `.moodle-dev/skills/moodle-upgrade-migration.md` — Use when upgrading a Moodle plugin across versions, fixing deprecated API usage, or migrating to Moodle 4.x/5.x (incl. 5.1/5.2/5.3 LTS) conventions — print_error, add_to_log, formslib changes, external_api namespace, Hooks API, /public doc-root, Routing Engine, PSR-4 migration, PHP 8.1–8.4 upgrades, and required upgrade.txt notes.
- `.moodle-dev/skills/moodle-web-services.md` — Use when adding/calling Moodle web services or external functions — db/services.php, classes/external/, REST/SOAP/AJAX protocols, tokens, capabilities, parameters/returns schemas, file uploads, and rate limiting.

## Reviewers / scaffolders

- `.moodle-dev/agents/moodle-reviewer.md` — Use this agent for a deep, Moodle-specific code review of a plugin or PR diff. Checks coding standards, security, privacy, lang strings, version bumps, deprecations, and tests. Returns a structured report.
- `.moodle-dev/agents/moodle-scaffolder.md` — Use this agent to generate a complete Moodle plugin skeleton from a brief description. Produces all required files for the plugin type with correct frankenstyle, license headers, version, privacy provider, capabilities, lang strings, and a smoke test.

## Workflows — when the user asks for one, read the file and follow its procedure

- `moodle-bump-version`: `.moodle-dev/commands/moodle-bump-version.md` — Bump version.php and add an upgrade.php step for a Moodle plugin.
- `moodle-capability-audit`: `.moodle-dev/commands/moodle-capability-audit.md` — Audit a plugin's capabilities — verifies db/access.php declarations match runtime require_capability/has_capability calls, checks risk bitmasks, default archetypes, and lang strings.
- `moodle-codestyle`: `.moodle-dev/commands/moodle-codestyle.md` — Run phpcs with the Moodle coding standard and fix reported issues.
- `moodle-marketplace-check`: `.moodle-dev/commands/moodle-marketplace-check.md` — Pre-submission check for the Moodle Marketplace (formerly the Plugins Directory) — runs the official plugin contribution checklist and approval blockers against a plugin and reports PASS / WARN / FAIL with fixes.
- `moodle-mustache-lint`: `.moodle-dev/commands/moodle-mustache-lint.md` — Lint Mustache templates for accessibility, security, hard-coded strings, and Moodle template conventions.
- `moodle-new-plugin`: `.moodle-dev/commands/moodle-new-plugin.md` — Scaffold a new Moodle plugin (asks for type + name).
- `moodle-privacy-audit`: `.moodle-dev/commands/moodle-privacy-audit.md` — Audit a Moodle plugin's privacy provider for completeness against its DB schema.
- `moodle-security-review`: `.moodle-dev/commands/moodle-security-review.md` — Run the Moodle security checklist on a file, directory, or entire plugin.
- `moodle-string-check`: `.moodle-dev/commands/moodle-string-check.md` — Find hard-coded English strings that should use get_string() / Mustache {{#str}}.

<!-- moodle-dev:end -->
