# moodle-dev

> The most complete Moodle development toolkit for AI coding assistants — skills, slash commands, and subagents that turn your assistant into a Moodle expert.
> **Native plugin for [Claude Code](https://docs.anthropic.com/claude/docs/claude-code); ships with adapters for [Cursor](adapters/cursor/), [GitHub Copilot](adapters/copilot/), [Aider](adapters/aider/), [Continue](adapters/continue/), [`AGENTS.md`](adapters/agents/) (Codex, Gemini CLI, Windsurf, Cline, Zed, …), and a [paste-anywhere bundle](adapters/generic/PROMPTS.md).**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.7.0-blue.svg)](CHANGELOG.md)
[![Claude Code Plugin](https://img.shields.io/badge/Claude%20Code-Plugin-8A2BE2.svg)](https://docs.anthropic.com/claude/docs/claude-code)
[![Cursor](https://img.shields.io/badge/Cursor-Rules-black.svg)](adapters/cursor/)
[![Copilot](https://img.shields.io/badge/Copilot-Chatmodes-24292e.svg)](adapters/copilot/)
[![Aider](https://img.shields.io/badge/Aider-Conventions-orange.svg)](adapters/aider/)
[![Continue](https://img.shields.io/badge/Continue-Rules-blueviolet.svg)](adapters/continue/)
[![AGENTS.md](https://img.shields.io/badge/AGENTS.md-Codex%20%7C%20Gemini%20%7C%20Windsurf-555.svg)](adapters/agents/)
[![Moodle 4.5 LTS – 5.3 LTS](https://img.shields.io/badge/Moodle-4.5%20LTS%20%E2%80%93%205.3%20LTS-orange.svg)](https://moodledev.io)
[![MCP companion](https://img.shields.io/badge/MCP-moodle--mcp-8A2BE2.svg)](https://github.com/SaadRahman01/moodle-mcp)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

Scaffolds plugins, writes XMLDB upgrades, audits privacy/security, generates PHPUnit + Behat tests, builds AMD modules, reviews PRs — all following official Moodle coding standards (PSR-4, frankenstyle, MOODLE_INTERNAL, GPL headers, `get_string`, `$DB`).

> 🔌 **Companion MCP server:** [`moodle-mcp`](https://github.com/SaadRahman01/moodle-mcp) — live `moodledev.io` documentation search inside Claude Desktop / Code, Cursor, Continue, Cline. `pipx install moodle-devtools-mcp`.

![moodle-dev demo: /moodle-new-plugin scaffolds local_feedbackbox for Moodle 5.3, then /moodle-marketplace-check reviews it](docs/demo/demo.gif)

<sub>Real session, idle waits cut. Claude Code + moodle-dev scaffolds a plugin for a 5.3 site, then runs the Marketplace pre-submission check on it.</sub>

---

## Why this plugin

**Measured, not claimed:** [`bench/`](bench/) runs the same prompts through Claude Code with and without moodle-dev and scores the output with `phpcs --standard=moodle` plus 9 Moodle-specific checks. See [Benchmark](#benchmark).

Claude already knows PHP. It does **not** know:
- Moodle's frankenstyle conventions (`local_<name>`, `mod_<name>`, `block_<name>`, ...)
- XMLDB editor workflow + `upgrade_plugin_savepoint` rules
- Privacy API contracts (`null_provider` vs `request\plugin\provider`)
- Capability + sesskey + `require_login` security pattern
- Moodle 4.4+ Hooks API vs legacy `lib.php` callbacks
- `pluginfile.php` file-serving callback
- Behat + PHPUnit Moodle harness (`resetAfterTest`, generators, tags)
- AMD/RequireJS + grunt build
- Mobile app remote templates + `get_remote_addons`

This plugin teaches Claude all of it. Auto-activates when Claude detects Moodle work.

---

## Install

### Claude Code (native plugin)

```
/plugin marketplace add https://github.com/SaadRahman01/claude-moodle-dev
/plugin install moodle-dev@moodle-dev
```

(If `git@github.com` SSH auth fails, use the full `https://` URL as shown above.)

Local dev: `/plugin marketplace add /absolute/path/to/claude-moodle-dev`.
Verify: `/plugin list`.

### One-liner installer (any non-Claude assistant)

```
./install.sh <cursor|copilot|aider|continue|agents|generic> [--dest <path>]
```

Defaults to current directory. Or copy manually as below.

### Cursor

Copy `adapters/cursor/.cursor/` into your project (or `~/.cursor/` for global use). Each skill becomes an on-demand rule; agents and commands surface via `@<name>` mentions in chat.

### GitHub Copilot

Copy `adapters/copilot/.github/` into your repo. `copilot-instructions.md` is applied to every chat in the repo; per-skill chatmodes appear in the chat-mode picker.

### Aider

Drop `adapters/aider/CONVENTIONS.md` into your project root and add it to `.aider.conf.yml`:

```yaml
read:
  - CONVENTIONS.md
```

Load individual skills on demand with `/read-only adapters/aider/skills/<name>.md`.

### Continue.dev

Copy `adapters/continue/` into `~/.continue/` (merge with existing `config.yaml`). Skills load as rules; commands appear as slash prompts.

### Codex, Gemini CLI, Windsurf, Cline, Zed, Kiro (AGENTS.md)

```
./install.sh agents --dest /path/to/your/moodle
```

Writes `AGENTS.md` (an index + hard rules) and `.moodle-dev/` (full skills, read on demand). An existing `AGENTS.md` is kept — moodle-dev merges its block between markers and re-running updates it in place.

### Any other assistant

Paste relevant sections from [`adapters/generic/PROMPTS.md`](adapters/generic/PROMPTS.md) — it's one self-contained markdown file with every skill, agent, and command. Works with anything that takes a system prompt.

---

## Companion MCP server: live Moodle docs

[`moodle-mcp`](https://github.com/SaadRahman01/moodle-mcp) is a separate Model Context Protocol server that gives any MCP-capable client (Claude Desktop / Code, Cursor, Continue, Cline, Windsurf) live access to the canonical Moodle developer documentation. The skills here teach conventions; the MCP server provides authoritative lookups.

### What it adds

| Tool | What it returns |
|------|-----------------|
| `search_moodle_docs(query, limit, offset)` | Top hits on `moodledev.io` with title, URL, headings, excerpt. Synonym expansion (`cap`→`capability`, `ws`→`webservice`, `hook`↔`listener`), quoted-phrase boost, BM25 scoring, pagination. |
| `fetch_moodle_page(url)` | Full body + headings for one page — follow-up after a search. |
| `get_hooks_api_listeners()` | Core Hooks API index + detected hook classes. |
| `get_capability_docs(component?)` | Access API + `RISK_*` quick-reference; optional component scope. |
| `lookup_db_xmldb(query)` | XMLDB / schema / `upgrade.php` patterns. |
| `list_plugin_types()` | Every Moodle plugin type with one-line hint + docs URL. |
| `get_version_info()` | Current Moodle versions parsed from `/general/releases`. |
| `search_tracker(query, limit)` | Issue search against the Moodle tracker (Jira Cloud, `moodle.atlassian.net`). |

Plus MCP **resources** (`moodle://docs/apis/...`) and **prompts** (`moodle-plugin-skeleton`, `moodle-capability-review`, `moodle-hooks-migration`).

No API keys. Sitemap + disk cache + conditional GET. Pairs cleanly with this plugin.

### Install (Claude Code)

Auto-wired when installing this plugin via marketplace. Requires [`uv`](https://docs.astral.sh/uv/) on PATH:

```
brew install uv      # or: pip install uv
```

The plugin's `mcpServers` entry runs `uvx --from moodle-devtools-mcp moodle-mcp` on demand — no manual `pipx install` needed.

Manual install (any client):

```
pipx install moodle-devtools-mcp
claude mcp add moodle moodle-mcp
```

> The package is `moodle-devtools-mcp` on PyPI; the command it installs is `moodle-mcp`. Don't `pip install moodle-mcp`: that name belongs to an unrelated project.

Other clients: see [`moodle-mcp` README](https://github.com/SaadRahman01/moodle-mcp#wire-it-up-to-your-assistant).

---

## What's inside

### Skills (auto-activate)

| Skill | Triggers on |
|-------|-------------|
| `moodle-plugin-development` | Creating/modifying any plugin (all types) |
| `moodle-phpunit-testing` | Writing/running PHPUnit tests |
| `moodle-behat-testing` | Writing/running Behat acceptance tests |
| `moodle-amd-javascript` | AMD modules, ES6, grunt build |
| `moodle-web-services` | REST/AJAX/external functions, tokens |
| `moodle-security-audit` | Security review, capability/sesskey audit |
| `moodle-privacy-gdpr` | Privacy provider, GDPR compliance |
| `moodle-performance` | MUC caching, query tuning, ad-hoc tasks |
| `moodle-accessibility` | WCAG 2.1 AA, ARIA, screen reader checks |
| `moodle-theme-development` | Boost child themes, SCSS, layouts |
| `moodle-upgrade-migration` | Cross-version upgrades, deprecations |
| `moodle-mobile-app` | Mobile app remote templates, addons |
| `moodle-hooks-api` | 4.4+ Hooks API: authoring, listening, migrating magic callbacks |
| `moodle-ai-subsystem` | `core_ai` providers, placements, actions, policy, rate limits (5.3 adds Claude provider) |
| `moodle-backup-restore` | Backup/restore API: activity tasks, stepslib, id mapping, files, decode rules, round-trip tests |
| `moodle-routing-rest-api` | Routing Engine, `#[route]`, `/api/rest/v2`, 5.3 `#[scopeset]`, OAuth 2 + personal access tokens, DI |
| `moodle-report-builder` | System reports, datasources, entities, columns, filters, conditions |
| `moodle-forms` | `moodleform`, dynamic/modal forms, editor + filemanager, `mod_form.php` |
| `moodle-events-logging` | Events API: defining, triggering, observers, logstores, event tests |
| `moodle-react-design-system` | 5.2+ React/ESM: `js/esm/src`, import maps, `render_react_component()`, Design System tokens, colour modes, Jest |

### Slash commands

| Command | What it does |
|---------|--------------|
| `/moodle-new-plugin` | Scaffold a new plugin (asks type + name) |
| `/moodle-bump-version` | Bump `version.php` + add upgrade step |
| `/moodle-privacy-audit` | Check privacy provider correctness |
| `/moodle-security-review` | Run security checklist on a file/plugin |
| `/moodle-string-check` | Find hard-coded English needing `get_string` |
| `/moodle-codestyle` | Run `phpcs` with Moodle ruleset |
| `/moodle-mustache-lint` | Lint Mustache templates: a11y, security, hard-coded strings |
| `/moodle-capability-audit` | Cross-check `db/access.php` against runtime `has_capability` use |
| `/moodle-marketplace-check` | Pre-submission check for the [Moodle Marketplace](https://marketplace.moodle.com): official approval blockers, metadata, coding — PASS/WARN/FAIL with fixes |

### Auto-fix hook

After Claude writes or edits a `.php` file inside a Moodle plugin, a `PostToolUse` hook runs `phpcbf --standard=moodle` on it, then hands anything phpcbf can't fix (missing docblocks, `@copyright`/`@license` tags, …) back to Claude to fix. Formatting rules in skills alone don't stick, so the plugin enforces them: in the [benchmark](#benchmark), runs with the hook averaged 0.0 moodle-cs errors vs 6.4 without it.

Needs [moodle-cs](https://github.com/moodlehq/moodle-cs). The hook finds it in a Moodle checkout's `vendor/bin`, on `PATH`, or in your global composer dir; without it the hook does nothing.

```
composer global config allow-plugins.dealerdirect/phpcodesniffer-composer-installer true
composer global require moodlehq/moodle-cs
```

Turn it off with `MOODLE_DEV_AUTOFIX=0`, or keep the formatting fixes but skip the feedback with `MOODLE_DEV_AUTOFIX_REPORT=0`. Point at a specific install with `MOODLE_DEV_PHPCBF=/path/to/phpcbf`.

### Subagents

| Agent | Use case |
|-------|----------|
| `moodle-reviewer` | Deep PR review against Moodle coding standards |
| `moodle-scaffolder` | Generates a plugin skeleton from a brief |

---

## Example: from prompt to plugin

**You:**

> Build a `local_attendance_export` plugin that lets teachers export per-course attendance as CSV. Needs a capability, a settings page, and a CLI script.

**Claude (with this plugin loaded) generates:**

```
local/attendance_export/
├── version.php                            # 2026120800, requires 2026100500 (5.3 LTS)
├── settings.php                           # admin_setting_configtext for default delimiter
├── lib.php                                # local_attendance_export_extend_navigation()
├── cli/export.php                         # require($CFG->libdir . '/clilib.php'); cli params
├── classes/
│   ├── exporter.php                       # business logic, uses $DB
│   ├── output/renderer.php
│   └── privacy/provider.php               # null_provider (no user data stored)
├── db/
│   ├── access.php                         # local/attendance_export:export
│   └── install.xml                        # (empty — no tables)
├── lang/en/local_attendance_export.php    # pluginname, capability, settings strings
└── tests/exporter_test.php                # PHPUnit, resetAfterTest, generator
```

Every file follows Moodle conventions. `require_capability` + `require_sesskey` wired. PHPUnit test uses `$this->getDataGenerator()`. Privacy provider declared. `version.php` bumped correctly.

---

## Example prompts

See [EXAMPLES.md](EXAMPLES.md) for 30+ prompts covering scaffolding, upgrades, testing, security audits, performance tuning, theme work, and mobile app integration.

---

## Benchmark

Same prompt, two runs: Claude Code alone vs. Claude Code + moodle-dev. Output is scored with `phpcs --standard=moodle` ([moodle-cs](https://github.com/moodlehq/moodle-cs)) and 9 Moodle checks: GPL header, `MOODLE_INTERNAL`, `version.php`, privacy provider, lang strings, no superglobals, `require_login`, sesskey, SQL placeholders.

```
bench/run.sh            # needs Claude Code (CLI or VS Code extension), php, composer; 2 runs per prompt in bench/prompts/
```

Results land in `$TMPDIR/moodle-dev-bench/<date>/RESULTS.md` (outside the repo, so the baseline cannot read the skills). Works with the Claude Code CLI or the VS Code extension's bundled binary; override with `CLAUDE_BIN`. Add your own prompts to `bench/prompts/` — PRs with new tasks welcome.

**Round 2 (2026-12-08, Claude Code 2.1.259, default model, 6 prompts × 3 runs × 2 variants = 36 runs):**

| | baseline | with moodle-dev |
| --- | ---: | ---: |
| **5.3 REST API task:** route in `classes/route/api` + `#[scopeset]` | 0/3 runs | **3/3 runs** |
| Task-specific checks (backup/restore, route scopes, Hooks API) | 58/66 | **66/66** |
| Runs that shipped PHPUnit tests | 0/18 | **12/18** |
| Runs missing the privacy provider (Marketplace blocker) | 4/18 | **1/18** |
| Generic Moodle checks (GPL header, `require_login`, sesskey, SQL placeholders…) | 158/162 | 160/162 |
| phpcs errors per run (avg) | 8.4 | 15.0 (9.7 excluding test files) |
| Runs that invoked a moodle-dev skill | — | 16/18 |

What it shows:
- **Where it matters most is new APIs.** Without moodle-dev, the model never put the 5.3 REST route where the Routing Engine expects it and never declared scopes. With it, every run did. It also writes tests and remembers the privacy provider.
- **On security basics, today's model is already good** without help. Both variants pass nearly every generic check.
- **Skills alone did not improve code style:** phpcs errors vary a lot between runs (9–44 on the same prompt), and the extra test files add more. The most common error in both variants is a blank line after `{`. That is why the plugin now ships the [auto-fix hook](#auto-fix-hook) (round 3 below).

Raw per-task results: [`bench/RESULTS-2026-12-08.md`](bench/RESULTS-2026-12-08.md).

**Round 3 (2026-12-09, auto-fix hook, prompts 01/02/03/05/06 × 3 runs = 15 runs per variant):**

| | baseline | moodle-dev, no hook | moodle-dev + hook |
| --- | ---: | ---: | ---: |
| phpcs errors per run (avg) | 5.3 | 6.4 | **0.0** |
| phpcs warnings per run (avg) | 2.1 | 1.3 | 1.4 |
| Generic Moodle checks | 131/135 | 133/135 | 134/135 |
| Task-specific checks | 28/36 | 36/36 | 35/36 |
| Runs that shipped PHPUnit tests | 0/15 | 10/15 | 10/15 |

- **With the hook, every run on every task finished with zero moodle-cs errors**, tests included. phpcbf fixes the formatting; Claude fixes the rest (docblocks, `@package` tags) from the hook's feedback.
- Warnings are untouched: the hook only reports errors (severity 5).
- Caveats: baseline and no-hook columns are the round-2 runs of the same prompts, not a fresh run. The one task-check miss is a run that added the primary-nav item through the legacy `lib.php` callback, which 5.3 no longer calls; the Hooks API skill now says so explicitly.

Raw per-task results: [`bench/RESULTS-2026-12-09-hook.md`](bench/RESULTS-2026-12-09-hook.md).

## Comparison

|  | Vanilla Claude | + moodle-dev |
|--|----------------|--------------|
| Knows frankenstyle naming | partial | yes |
| Bumps `version.php` correctly | no | yes |
| Adds `upgrade_plugin_savepoint` | no | yes |
| Writes privacy provider | rarely | always |
| Adds `require_sesskey` on POST | no | yes |
| Uses `$DB` not raw SQL | partial | yes |
| Uses `get_string()` not English literals | no | yes |
| Generates passing PHPUnit + Behat | no | yes |
| Knows Moodle 4.4 Hooks API | no | yes |
| Generates `pluginfile.php` callback | no | yes |
| Mobile app remote templates | no | yes |
| Moodle Marketplace approval blockers | no | `/moodle-marketplace-check` |
| Detects target Moodle version (`$branch`) | no | yes |

---

## Repository layout

```
.claude-plugin/         # Claude Code plugin manifest
skills/                 # canonical skills (Claude reads these directly)
agents/                 # canonical subagents
commands/               # canonical slash commands

adapters/               # generated per-assistant — DO NOT hand-edit
  cursor/.cursor/rules/*.mdc
  copilot/.github/copilot-instructions.md + chatmodes/*.chatmode.md
  aider/CONVENTIONS.md + skills/ + commands/
  continue/config.yaml + rules/ + prompts/
  agents/AGENTS.md + .moodle-dev/   # AGENTS.md standard (Codex, Gemini CLI, Windsurf, ...)
  generic/PROMPTS.md    # paste-anywhere single-file bundle

bench/                  # before/after benchmark: prompts, run.sh, score.py
docs/demo/demo.tape     # vhs script for the README demo GIF

scripts/build-adapters.py   # regenerates adapters/ from canonical files
install.sh                  # one-liner adapter installer for non-Claude assistants
tests/run.sh                # structural test harness (run before commit)
docs/ADAPTER_AUTHORING.md   # how to add a new assistant
hooks/                      # Claude Code plugin hooks: hooks.json + moodle-autofix.sh (phpcbf after PHP writes)
.githooks/pre-commit        # phpcs + PHPUnit + version.php monotonicity (install: git config core.hooksPath .githooks)
.github/workflows/lint.yml     # CI: JSON, frontmatter, adapter sync, links, spellcheck, actionlint
.github/workflows/release.yml  # tag-driven release: bundle + changelog extraction + GH release
.github/CODEOWNERS          # auto-review routing
.github/dependabot.yml      # weekly GitHub Actions updates
SECURITY.md                 # vulnerability disclosure policy
```

### Editing workflow

1. Edit canonical files under `skills/`, `agents/`, or `commands/`.
2. Run `python3 scripts/build-adapters.py` to regenerate adapters.
3. Commit both. CI fails if `adapters/` drifts from canonical source.

---

## Compatibility

| Moodle | Status |
|--------|--------|
| 5.3    | supported (**LTS**, default target — route scopes, Classic removed, colour modes; released 2026-10-05) |
| 5.2    | supported (PHP 8.3 min, `/public` doc-root, React core, Oracle dropped — releases 2026-04-20) |
| 5.1    | supported (PHP 8.2 min, `/public` doc-root introduced, Routing Engine) |
| 5.0    | supported |
| 4.5    | supported (LTS) |
| 4.4    | supported (Hooks API) |
| 4.3    | supported (legacy callbacks) |
| 4.2    | supported (`core_external` namespace) |
| ≤ 4.1  | best-effort (older external_api) |

PHP support: 8.1+ for Moodle 4.x, 8.2+ for 5.0/5.1, 8.3+ for 5.2/5.3. PHP 8.4 tested on 5.1+. Some skills note Moodle-version-specific differences.

---

## Roadmap

- [x] Auto-fix hook: run `phpcbf --standard=moodle` on PHP files Claude writes (benchmark showed style rules alone don't stick)
- [ ] `moodle-question-bank` skill (qtype/qbank deeper coverage)
- [ ] `moodle-h5p` skill
- [ ] `moodle-lti-tool` skill (LTI 1.3 tool/provider)
- [ ] `moodle-analytics` skill (analytics models)
- [ ] `moodle-cli-script` slash command
- [ ] `moodle-translation-export` slash command
- [x] MCP server wrapping `moodledev.io` docs search — [`moodle-mcp`](https://github.com/SaadRahman01/moodle-mcp)
- [ ] MCP server for live Moodle dev instance (XMLDB editor, purge caches)

Vote / request: [open an issue](https://github.com/SaadRahman01/claude-moodle-dev/issues/new/choose).

---

## Contributing

PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Quick path:

1. Fork
2. Add a skill: `skills/<name>/SKILL.md` with `name` + `description` frontmatter
3. Add a command: `commands/<name>.md` with frontmatter
4. Add an agent: `agents/<name>.md` with frontmatter
5. PR — CI lints JSON + frontmatter automatically

---

## License

MIT — see [LICENSE](LICENSE).

Code Claude generates with these skills should ship as **GPL-3.0-or-later** to be accepted on the Moodle Marketplace.

---

## Credits

Built by [Saad Rahman](https://github.com/SaadRahman01). 
Powered by [Claude Code](https://docs.anthropic.com/claude/docs/claude-code) and the [Moodle Developer Documentation](https://moodledev.io).

If this saves you time, ⭐ the repo — helps others find it.
