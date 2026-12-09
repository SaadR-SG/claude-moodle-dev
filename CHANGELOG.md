# Changelog

All notable changes to `moodle-dev` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.7.0] - 2026-12-09

### Added

- 7 skills: `moodle-ai-subsystem`, `moodle-backup-restore`, `moodle-routing-rest-api`, `moodle-report-builder`, `moodle-forms`, `moodle-events-logging`, `moodle-react-design-system`, each verified against the Moodle v5.3.0 source.
- `/moodle-marketplace-check`: pre-submission check against the official plugin contribution checklist and approval blockers (the Plugins Directory moved to the Moodle Marketplace).
- Version detection: `moodle-plugin-development`, `/moodle-new-plugin` and `moodle-scaffolder` read the site's `$branch` from `public/version.php` / `version.php` and adjust advice.
- `AGENTS.md` adapter (`adapters/agents/`, `./install.sh agents`) for Codex, Gemini CLI, Windsurf, Cline, Zed and Kiro. Merges into an existing `AGENTS.md` between markers.
- `bench/`: before/after benchmark (Claude Code with vs. without moodle-dev), scored with `phpcs --standard=moodle` plus 9 Moodle checks.
- `docs/demo/demo.tape`: vhs script for the README demo GIF.
- `.github/social-preview.png` (1280×640) rendered from the SVG.

- **Auto-fix hook** (`hooks/hooks.json`, `hooks/moodle-autofix.sh`): after Claude writes or edits a `.php` file inside a Moodle plugin, runs `phpcbf --standard=moodle` and feeds remaining moodle-cs errors back to Claude. No-op without moodle-cs; `MOODLE_DEV_AUTOFIX=0` disables it.
- Benchmark: harder 5.3 prompts (backup/restore, route scopes, Hooks API) with per-prompt checks, `BENCH_REPS`/`BENCH_JOBS`/`BENCH_ONLY`, resume, skill-use tracking, "runs with tests". Round-2 results (36 runs) in `bench/RESULTS-2026-12-08.md`.
- Benchmark round 3: with the auto-fix hook, 0.0 moodle-cs errors per run across 15 runs (vs 6.4 without the hook, 5.3 baseline). Results in `bench/RESULTS-2026-12-09-hook.md`.

### Changed

- `moodle-hooks-api`, `moodle-plugin-development`: primary navigation must use `\core\hook\navigation\primary_extend`; a `<component>_extend_navigation_primary()` function is never called.
- README: Benchmark section, AGENTS.md install, 5.3 LTS compatibility row, new skills/commands.
- Continue adapter `config.yaml` version now follows `plugin.json` (was hard-coded `0.3.0`).

### Fixed

- README told users to `pipx install moodle-mcp`, but that PyPI name belongs to an unrelated project. It now installs `moodle-devtools-mcp` from PyPI (the plugin's MCP entry uses `uvx --from moodle-devtools-mcp moodle-mcp`).

## [0.6.0] - 2026-12-08

### Added

- Moodle 5.3 LTS support (#7): `moodle-upgrade-migration` gains a 5.3 section (PHP/DB minimums, Classic theme removal, `\external_*` + `FEATURE_GROUPMEMBERSONLY` deprecations, linear navigation, sticky footer, route scopes, colour modes, OAuth 2 server, AI provider changes).
- `moodle-web-services`: 5.3 route `#[scopeset]` / `#[unscoped_resource]` requirement.
- `moodle-theme-development`: Classic removal + colour-mode-safe styling.
- Plugin manifest auto-wires `moodle-mcp` via `uvx` (requires `uv` on PATH) — no manual install.

### Changed

- Default `$plugin->requires` is now 5.3 LTS (`2026100500`); `$plugin->supported` example added. `/moodle-new-plugin` offers 4.5 LTS for wider reach.
- README badges: version 0.6.0, Moodle 4.5 LTS – 5.3 LTS.
- Tracker links point at `moodle.atlassian.net` (Jira Cloud).
- Companion `moodle-mcp` v0.4.0+ reports 5.3 as current LTS correctly.

## [0.5.0] - 2026-06-06

### Added

- **Companion MCP server** [`moodle-mcp`](https://github.com/SaadRahman01/moodle-mcp) v0.2.0 — Model Context Protocol server exposing live `moodledev.io` documentation search to Claude Desktop, Claude Code, Cursor, Continue, Cline, Windsurf. Eight tools:
  - `search_moodle_docs(query, limit, offset)` — BM25 scoring, synonym expansion (`cap`→`capability`, `ws`→`webservice`, `hook`↔`listener`), quoted-phrase boost, pagination
  - `fetch_moodle_page(url)` — full body + headings for one page
  - `get_hooks_api_listeners()` — core Hooks API index
  - `get_capability_docs(component?)` — Access API + `RISK_*` reference
  - `lookup_db_xmldb(query)` — XMLDB / schema / upgrade patterns
  - `list_plugin_types()` — plugin types with docs URL
  - `get_version_info()` — current Moodle versions
  - `search_tracker(query, limit)` — tracker.moodle.org (Jira) search
  - Plus MCP resources (`moodle://docs/apis/...`) and prompts (`moodle-plugin-skeleton`, `moodle-capability-review`, `moodle-hooks-migration`)
- README: new "Companion MCP server" section + MCP badge.
- `SECURITY.md` — vulnerability disclosure policy + scope.
- `.github/CODEOWNERS` — review routing.
- `.github/dependabot.yml` — weekly GitHub Actions updates.
- `.github/workflows/release.yml` — tag-driven GitHub release with version sync check, changelog extraction, source bundle + SHA256SUMS.
- `.github/social-preview.svg` — 1280×640 OG image template.
- `tests/run.sh` — 85-check structural harness (frontmatter, activation contracts, manifests, generator drift, tabs).
- `tests/test_build_adapters.py` — 6 unit tests for `parse()` and `load_all()`.
- `install.sh` — one-liner adapter installer for non-Claude assistants (`./install.sh cursor`, etc.).
- `docs/ADAPTER_AUTHORING.md` — guide for adding a new AI assistant adapter.
- `.codespellignore` — repo-specific vocabulary.

### Changed

- Lint workflow: broken intra-repo links now error (was warning); 400-line skill budget enforced; runs `tests/run.sh`.
- New CI jobs: `spellcheck` (codespell), `actionlint`, `linkcheck` (lychee).
- README + CONTRIBUTING reflect new files and one-liner installer.

## [0.4.0] - 2026-05-28

### Added

- **Moodle 5.1 support** (released 2025-10-06): `/public` document root, Routing Engine, PHP 8.2 min with 8.3/8.4 supported, sodium ext requirement, DB prefix 10-char cap.
- **Moodle 5.2 support** (releases 2026-04-20): PHP 8.3 min with 8.4 supported, upgrade path from 4.4+, Oracle removed, DB minimums bumped (PostgreSQL 16 / MySQL 8.4 / MariaDB 10.11 / MSSQL 2019), React in core via importmaps, Composer for third-party libs, OpenTelemetry.
- **PHP 8.4 migration section** in `moodle-upgrade-migration` skill: implicit nullable params hard-deprecation, `E_STRICT` removal, CSV escape param, XML callable form, `mb_trim()` family, `DatePeriod::createFromISO8601String()`.
- 5.1 deprecations catalogued: `file_encode_url()`, device theme functions, quiz callback classes, `course/changenumsections.php`, course max-sections setting.
- 5.2 final deprecations catalogued: `core/modal_factory`, `core/modal_registry`, pre-PHP 7 constructors, ≤ 4.4 `lib/deprecatedlib.php` entries.

### Changed

- README compatibility table extended through Moodle 5.2; PHP support line clarified per Moodle release.
- `moodle-plugin-development` `version.php` example uses 4.5 LTS (`2024100700`) as `$plugin->requires` with inline cheatsheet for 5.0/5.1/5.2 minimums.
- Adapters regenerated for Cursor, Copilot, Aider, Continue, generic bundle.

### Compatibility notes

- Projects targeting Moodle ≤ 5.0 / PHP ≤ 8.3: pin to tag `v0.3.0` or use the `moodle-4.x-5.0` maintenance branch.

## [0.3.0] - 2026-05-23

### Added

- **Multi-assistant adapters** — generated from canonical skills/agents/commands:
  - Cursor (`.cursor/rules/*.mdc`)
  - GitHub Copilot (`.github/copilot-instructions.md` + `chatmodes/*.chatmode.md` + `prompts/*.prompt.md`)
  - Aider (`CONVENTIONS.md` + per-skill `read-only` files)
  - Continue.dev (`config.yaml` + rules + prompts)
  - Generic single-file paste-anywhere bundle (`adapters/generic/PROMPTS.md`)
- `scripts/build-adapters.py` — regenerates all adapters from canonical sources.
- New skill: `moodle-hooks-api` — authoring + listening + migrating magic callbacks (Moodle 4.4+).
- New commands:
  - `/moodle-mustache-lint` — accessibility/security/string lint on `.mustache` templates.
  - `/moodle-capability-audit` — cross-check `db/access.php` against runtime `has_capability` calls.
- `.githooks/pre-commit` — phpcs (Moodle standard) + PHPUnit on staged tests + `version.php` monotonic bump check.
- CI: adapters-in-sync check, skill-dir/name match, intra-repo broken-link warning.

### Changed

- README restructured to document install for Claude Code + Cursor + Copilot + Aider + Continue + generic.
- `plugin.json` / `marketplace.json` descriptions updated for 13 skills / 8 commands.

## [0.2.0] - 2026-05-02

### Added

- 11 new skills:
  - `moodle-phpunit-testing` — Moodle's PHPUnit harness, generators, mocking, CI
  - `moodle-behat-testing` — feature files, custom steps, generators, JS scenarios
  - `moodle-amd-javascript` — AMD modules, grunt build, `core/ajax`, `core/templates`, `core/modal`, `core/pending`
  - `moodle-web-services` — `db/services.php`, external functions, REST/AJAX, tokens, file uploads
  - `moodle-security-audit` — capability/sesskey/input/SQL/XSS/file/SSRF checklist
  - `moodle-privacy-gdpr` — null vs full provider, metadata, contextlists, userlists, subsystem links
  - `moodle-performance` — MUC caching, recordsets, ad-hoc tasks, locks, OPcache, profiling
  - `moodle-accessibility` — WCAG 2.1 AA in Mustache + AMD, ARIA, contrast, keyboard, screen readers
  - `moodle-theme-development` — Boost child themes, SCSS hooks, layouts, renderer overrides, settings
  - `moodle-upgrade-migration` — deprecated APIs, PHP 8.x migrations, Moodle 3→4→5 transitions, `upgrade.txt`
  - `moodle-mobile-app` — `db/mobile.php`, remote templates, Ionic directives, offline functions, push
- 6 slash commands:
  - `/moodle-new-plugin` — scaffold a new plugin
  - `/moodle-bump-version` — bump `version.php` + add upgrade step
  - `/moodle-privacy-audit` — verify privacy provider matches DB schema
  - `/moodle-security-review` — run the security checklist
  - `/moodle-string-check` — find hard-coded English needing `get_string`
  - `/moodle-codestyle` — run + fix `phpcs --standard=moodle`
- 2 subagents:
  - `moodle-reviewer` — deep PR / code review
  - `moodle-scaffolder` — generate complete plugin skeleton from a brief
- Community files:
  - `CONTRIBUTING.md` with contribution guide for skills, commands, agents
  - `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1)
  - `EXAMPLES.md` with 30+ real example prompts
  - `.github/ISSUE_TEMPLATE/bug_report.yml` + `feature_request.yml`
  - `.github/PULL_REQUEST_TEMPLATE.md`
  - `.github/workflows/lint.yml` — JSON validation, frontmatter checks, version sync
- Overhauled `README.md`:
  - Compelling intro, badges, value proposition vs vanilla Claude
  - Tables of skills / commands / agents
  - Worked example prompt → generated plugin tree
  - Compatibility matrix
  - Roadmap

### Changed

- `plugin.json` + `marketplace.json` updated with new keywords, longer description, repository URL
- `marketplace.json` plugin description reflects new breadth

## [0.1.0] - 2026-04-25

### Added
- Initial release
- `moodle-plugin-development` skill: scaffolding, XMLDB, capabilities, web services, lang, hooks, privacy provider, coding standards, security checklist, plugin-type cheatsheet
