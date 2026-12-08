---
description: Use when building Moodle Report builder (core_reportbuilder) reports — system reports (system_report, system_report_factory::create), custom report sources (datasource), entities, columns, filters, conditions, joins/table aliases, row actions, can_view() permissions, default columns/conditions, core_reportbuilder_testcase/generator tests, Behat steps, or migrating table_sql/flexible_table to system reports.
tools: ['codebase', 'search', 'editFiles', 'runCommands']
---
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
