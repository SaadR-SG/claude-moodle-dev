---
description: Use when adding or fixing Moodle backup/restore support in a plugin — backup/moodle2/ tasks and stepslib files, backup_nested_element, set_source_table, annotate_ids, annotate_files, userinfo, restore_path_element, process_* methods, apply_activity_instance, set_mapping, get_mappingid, add_related_files, encode_content_links, decode rules, restore log rules, backup_local_plugin, block/qtype/format backup, and backup_controller/restore_controller tests.
tools: ['codebase', 'search', 'editFiles', 'runCommands']
---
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
