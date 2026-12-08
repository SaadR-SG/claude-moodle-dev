---
description: Use when building or debugging Moodle forms — moodleform subclasses, definition()/validation(), set_data/get_data/is_cancelled, setType PARAM_ cleaning, addRule, editor/filemanager with file_prepare_standard_editor, autocomplete, date selectors, repeat_elements, hideIf/disabledIf, dynamic_form with core_form/modalform or core_form/dynamicform, mod_form.php (moodleform_mod), and testing forms with mock_submit or Behat.
tools: ['codebase', 'search', 'editFiles', 'runCommands']
---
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
