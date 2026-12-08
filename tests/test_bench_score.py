"""Unit tests for bench/score.py.

Run: python3 -m unittest tests.test_bench_score
"""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("bench_score", ROOT / "bench" / "score.py")
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)  # type: ignore[union-attr]


class TaskChecksTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def test_parse_checks_reads_kinds_and_skips_comments(self) -> None:
        f = self.dir / "x.checks"
        f.write_text("# comment\nfile: db/hooks.php\nmatch: scopeset\nnomatch: _extend_navigation\n\n")
        self.assertEqual(bs.parse_checks(f), [
            ("file", "db/hooks.php"), ("match", "scopeset"), ("nomatch", "_extend_navigation")])

    def test_parse_checks_missing_file_is_empty(self) -> None:
        self.assertEqual(bs.parse_checks(self.dir / "nope.checks"), [])

    def test_run_task_checks(self) -> None:
        root = self.dir / "plugin"
        (root / "db").mkdir(parents=True)
        (root / "db" / "hooks.php").write_text("<?php $callbacks = [];")
        (root / "lib.php").write_text("<?php function local_x_extend_navigation() {}")
        results = bs.run_task_checks(root, [
            ("file", "db/hooks.php"),
            ("file", "classes/route/api/*.php"),
            ("match", r"\$callbacks"),
            ("nomatch", r"function \w+_extend_navigation"),
        ])
        self.assertEqual([ok for _, ok in results], [True, False, True, False])


class MoodleInternalCheckTests(unittest.TestCase):
    def test_namespaced_test_file_needs_no_guard(self) -> None:
        with TemporaryDirectory() as d:
            root = Path(d)
            (root / "tests").mkdir()
            (root / "version.php").write_text("<?php\ndefined('MOODLE_INTERNAL') || die();\n$plugin->component = 'local_x';\n$plugin->requires = 1;\n")
            (root / "tests" / "thing_test.php").write_text("<?php\nnamespace local_x;\nfinal class thing_test extends \\advanced_testcase {}\n")
            self.assertTrue(bs.check(root)["moodle_internal"])
            self.assertTrue(bs.has_tests(root))

    def test_unguarded_lib_file_fails(self) -> None:
        with TemporaryDirectory() as d:
            root = Path(d)
            (root / "lib.php").write_text("<?php\nfunction local_x_foo() {}\n")
            self.assertFalse(bs.check(root)["moodle_internal"])
            self.assertFalse(bs.has_tests(root))


class SkillsUsedTests(unittest.TestCase):
    def test_extracts_skill_tool_calls_from_stream_json(self) -> None:
        with TemporaryDirectory() as d:
            f = Path(d) / ".transcript.jsonl"
            events = [
                {"type": "system", "subtype": "init"},
                {"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "name": "Skill", "input": {"skill": "moodle-dev:moodle-plugin-development"}},
                    {"type": "tool_use", "name": "Write", "input": {"file_path": "x"}},
                ]}},
                {"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "name": "Skill", "input": {"skill": "moodle-dev:moodle-web-services"}},
                ]}},
            ]
            f.write_text("\n".join(json.dumps(e) for e in events) + "\nnot json\n")
            self.assertEqual(bs.skills_used(f), ["moodle-plugin-development", "moodle-web-services"])

    def test_missing_transcript_is_empty(self) -> None:
        self.assertEqual(bs.skills_used(Path("/nonexistent/.transcript.jsonl")), [])


class RunFinishedTests(unittest.TestCase):
    def _write(self, d: Path, events: list) -> Path:
        f = d / ".transcript.jsonl"
        f.write_text("\n".join(json.dumps(e) for e in events) + "\n")
        return f

    def test_finished_run_with_failed_tool_calls_counts_as_finished(self) -> None:
        # Regression: a tool_result with is_error:true inside a successful run
        # must not mark the whole run as failed (that wiped finished runs).
        with TemporaryDirectory() as d:
            f = self._write(Path(d), [
                {"type": "user", "message": {"content": [
                    {"type": "tool_result", "is_error": True, "content": "php: command blocked"}]}},
                {"type": "result", "subtype": "success", "is_error": False, "result": "done"},
            ])
            self.assertTrue(bs.run_finished(f))

    def test_usage_limit_run_is_not_finished(self) -> None:
        with TemporaryDirectory() as d:
            f = self._write(Path(d), [
                {"type": "system", "subtype": "init"},
                {"type": "result", "subtype": "success", "is_error": True,
                 "result": "You've hit your session limit"},
            ])
            self.assertFalse(bs.run_finished(f))

    def test_killed_run_without_result_is_not_finished(self) -> None:
        with TemporaryDirectory() as d:
            f = self._write(Path(d), [{"type": "system", "subtype": "init"}])
            self.assertFalse(bs.run_finished(f))
            self.assertFalse(bs.run_finished(Path(d) / "missing.jsonl"))


class RunDirsTests(unittest.TestCase):
    def test_run_dirs_handles_reps_and_flat_layout(self) -> None:
        with TemporaryDirectory() as d:
            v = Path(d)
            (v / "r1").mkdir()
            (v / "r2").mkdir()
            self.assertEqual([p.name for p in bs.run_dirs(v)], ["r1", "r2"])
            flat = v / "r1"
            self.assertEqual(bs.run_dirs(flat), [flat])


if __name__ == "__main__":
    unittest.main()
