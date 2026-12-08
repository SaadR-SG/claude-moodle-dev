"""Tests for hooks/moodle-autofix.sh (PostToolUse phpcbf auto-fix).

Run: python3 -m unittest tests.test_autofix_hook
The fix/report tests need moodle-cs; they use bench/.tools (bench/run.sh installs it)
or MOODLE_DEV_PHPCBF, and are skipped when neither is available.
"""
from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "moodle-autofix.sh"
TOOLS_PHPCBF = ROOT / "bench" / ".tools" / "vendor" / "bin" / "phpcbf"
PHPCBF = os.environ.get("MOODLE_DEV_PHPCBF") or (str(TOOLS_PHPCBF) if TOOLS_PHPCBF.exists() else "")

GPL = """<?php
// This file is part of Moodle - https://moodle.org/
//
// Moodle is free software: you can redistribute it and/or modify
// it under the terms of the GNU General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// Moodle is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.
//
// You should have received a copy of the GNU General Public License
// along with Moodle.  If not, see <https://www.gnu.org/licenses/>.
"""

CLASS_DOC = """
namespace local_x;

/**
 * Thing.
 *
 * @package    local_x
 * @copyright  2026 Test
 * @license    https://www.gnu.org/copyleft/gpl.html GNU GPL v3 or later
 */
class thing {
"""


def make_plugin(base: Path) -> Path:
    plugin = base / "local" / "x"
    (plugin / "classes").mkdir(parents=True)
    (plugin / "version.php").write_text(
        GPL + "\ndefined('MOODLE_INTERNAL') || die();\n\n$plugin->component = 'local_x';\n")
    return plugin


def run_hook(file_path: Path, env_extra: dict | None = None, tool: str = "Write") -> subprocess.CompletedProcess:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp")}
    if PHPCBF:
        env["MOODLE_DEV_PHPCBF"] = PHPCBF
    env.update(env_extra or {})
    payload = {"hook_event_name": "PostToolUse", "tool_name": tool,
               "tool_input": {"file_path": str(file_path)}}
    return subprocess.run(["bash", str(HOOK)], input=json.dumps(payload), capture_output=True,
                          text=True, env=env, timeout=60)


class SkipCases(unittest.TestCase):
    def test_non_php_file_is_ignored(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "styles.css"
            f.write_text(".a {\n\n    color: red;\n}\n")
            before = f.read_text()
            r = run_hook(f)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "")
            self.assertEqual(f.read_text(), before)

    def test_php_outside_moodle_plugin_is_ignored(self) -> None:
        with TemporaryDirectory() as d:
            f = Path(d) / "script.php"
            f.write_text("<?php\nclass a {\n\n    public $x = array();\n}\n")
            before = f.read_text()
            r = run_hook(f)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "")
            self.assertEqual(f.read_text(), before)

    def test_disabled_by_env(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "classes" / "thing.php"
            f.write_text(GPL + CLASS_DOC + "\n    public $x = array();\n}\n")
            before = f.read_text()
            r = run_hook(f, {"MOODLE_DEV_AUTOFIX": "0"})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(f.read_text(), before)

    def test_no_phpcbf_available_is_silent(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "classes" / "thing.php"
            f.write_text(GPL + CLASS_DOC + "\n    public $x = array();\n}\n")
            before = f.read_text()
            r = run_hook(f, {"MOODLE_DEV_PHPCBF": "/nonexistent/phpcbf", "PATH": "/usr/bin:/bin", "HOME": d})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "")
            self.assertEqual(f.read_text(), before)

    def test_bad_stdin_does_not_fail_the_tool(self) -> None:
        r = subprocess.run(["bash", str(HOOK)], input="not json", capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)


@unittest.skipUnless(PHPCBF, "moodle-cs not installed (run bench/run.sh once or set MOODLE_DEV_PHPCBF)")
class FixCases(unittest.TestCase):
    def test_fixes_formatting_and_reports_clean(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "classes" / "thing.php"
            f.write_text(GPL + CLASS_DOC + """
    /**
     * Go.
     *
     * @return array
     */
    public function go(): array {

        return array(1, 2);
    }
}
""")
            r = run_hook(f)
            self.assertEqual(r.returncode, 0, r.stderr)
            text = f.read_text()
            self.assertNotIn("array(1, 2)", text)
            self.assertNotIn("class thing {\n\n", text)  # PSR12.Classes.OpeningBraceSpace
            out = json.loads(r.stdout)
            self.assertNotIn("decision", out)
            ctx = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("phpcbf", ctx)
            self.assertIn("re-read", ctx)

    def test_reports_unfixable_issues_back_to_claude(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "classes" / "thing.php"
            f.write_text(GPL + CLASS_DOC + "\n    public function go() {\n        return 1;\n    }\n}\n")
            r = run_hook(f, tool="Edit")
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(r.stdout)
            self.assertEqual(out.get("decision"), "block")
            self.assertIn("Missing docblock", out["reason"])
            self.assertIn("thing.php:", out["reason"])

    def test_report_can_be_disabled(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "classes" / "thing.php"
            f.write_text(GPL + CLASS_DOC + "\n    public function go() {\n        return 1;\n    }\n}\n")
            r = run_hook(f, {"MOODLE_DEV_AUTOFIX_REPORT": "0"})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotIn('"block"', r.stdout)

    def test_clean_file_produces_no_output(self) -> None:
        with TemporaryDirectory() as d:
            plugin = make_plugin(Path(d))
            f = plugin / "classes" / "thing.php"
            f.write_text(GPL + CLASS_DOC + """    /**
     * Go.
     *
     * @return int
     */
    public function go(): int {
        return 1;
    }
}
""")
            r = run_hook(f)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
