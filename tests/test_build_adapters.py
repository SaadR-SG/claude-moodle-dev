"""Unit tests for the adapter generator.

Run: python3 -m unittest tests.test_build_adapters
or:  python3 tests/test_build_adapters.py
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import importlib.util
spec = importlib.util.spec_from_file_location("build_adapters", ROOT / "scripts" / "build-adapters.py")
ba = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ba)  # type: ignore[union-attr]


class ParseFrontmatterTests(unittest.TestCase):
    def _tmp(self, text: str) -> Path:
        f = NamedTemporaryFile("w", suffix=".md", delete=False)
        f.write(text)
        f.close()
        return Path(f.name)

    def test_parses_simple_frontmatter(self) -> None:
        p = self._tmp("---\nname: foo\ndescription: bar\n---\nbody\n")
        fm, body = ba.parse(p)
        self.assertEqual(fm["name"], "foo")
        self.assertEqual(fm["description"], "bar")
        self.assertEqual(body.strip(), "body")

    def test_no_frontmatter_returns_empty_dict(self) -> None:
        p = self._tmp("no fm here\n")
        fm, body = ba.parse(p)
        self.assertEqual(fm, {})
        self.assertIn("no fm here", body)

    def test_strips_surrounding_quotes(self) -> None:
        p = self._tmp('---\nname: "quoted"\n---\nx\n')
        fm, _ = ba.parse(p)
        self.assertEqual(fm["name"], "quoted")


class LoadAllTests(unittest.TestCase):
    def test_load_all_finds_known_skills(self) -> None:
        items = ba.load_all()
        skill_names = {fm.get("name") for fm, _, _ in items["skills"]}
        self.assertIn("moodle-plugin-development", skill_names)
        self.assertIn("moodle-phpunit-testing", skill_names)

    def test_load_all_finds_known_commands(self) -> None:
        items = ba.load_all()
        cmd_names = {fm.get("name") for fm, _, _ in items["commands"]}
        self.assertIn("moodle-new-plugin", cmd_names)

    def test_load_all_finds_known_agents(self) -> None:
        items = ba.load_all()
        agent_names = {fm.get("name") for fm, _, _ in items["agents"]}
        self.assertIn("moodle-reviewer", agent_names)


class BuildAgentsMdTests(unittest.TestCase):
    def setUp(self) -> None:
        from tempfile import TemporaryDirectory
        self._tmp = TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        self.data = {
            "skills": [({"description": "Use when testing X."}, "Skill body", "moodle-x")],
            "agents": [({"description": "Reviews code."}, "Agent body", "moodle-reviewer")],
            "commands": [({"description": "Does Y."}, "Run on $ARGUMENTS", "moodle-y")],
        }
        ba.build_agents_md(self.data, base=self.base)

    def test_writes_index_with_skill_pointer(self) -> None:
        text = (self.base / "AGENTS.md").read_text()
        self.assertIn("moodle-x", text)
        self.assertIn(".moodle-dev/skills/moodle-x.md", text)
        self.assertIn("Use when testing X.", text)

    def test_index_has_hard_rules_and_markers(self) -> None:
        text = (self.base / "AGENTS.md").read_text()
        self.assertIn("get_string()", text)
        self.assertIn(ba.AGENTS_MD_BEGIN, text)
        self.assertIn(ba.AGENTS_MD_END, text)

    def test_writes_skill_agent_and_command_files(self) -> None:
        self.assertIn("Skill body", (self.base / ".moodle-dev/skills/moodle-x.md").read_text())
        self.assertIn("Agent body", (self.base / ".moodle-dev/agents/moodle-reviewer.md").read_text())
        cmd = (self.base / ".moodle-dev/commands/moodle-y.md").read_text()
        self.assertNotIn("$ARGUMENTS", cmd)


class PluginVersionTests(unittest.TestCase):
    def test_plugin_version_matches_manifest(self) -> None:
        import json
        manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(ba.plugin_version(), manifest["version"])


if __name__ == "__main__":
    unittest.main()
