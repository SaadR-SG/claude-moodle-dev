---
description: Use when defining, triggering, observing or testing Moodle events (Events API 2) — classes/event/, \core\event\base, init() crud/edulevel/objecttable, course_module_viewed, add_record_snapshot, trigger(), db/events.php observers, logstore_standard, get_log_manager/sql_reader, redirectEvents() sinks, and log privacy.
tools: ['codebase', 'search', 'editFiles', 'runCommands']
---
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
