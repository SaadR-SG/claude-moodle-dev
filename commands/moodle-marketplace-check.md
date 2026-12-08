---
name: moodle-marketplace-check
description: Pre-submission check for the Moodle Marketplace (formerly the Plugins Directory) — runs the official plugin contribution checklist and approval blockers against a plugin and reports PASS / WARN / FAIL with fixes.
argument-hint: "[plugin-path] — defaults to cwd"
---

Check whether the plugin at the given path is ready to submit to the Moodle Marketplace (https://marketplace.moodle.com). The Plugins Directory has moved to the Marketplace; the approval checklist below is the one Moodle HQ publishes at https://moodledev.io/general/community/plugincontribution/checklist.

User's input: $ARGUMENTS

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
