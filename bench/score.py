#!/usr/bin/env python3
"""Score generated Moodle plugins: phpcs (moodle standard) + Moodle-specific checks.

Usage: bench/score.py <results-dir> [--phpcs path/to/phpcs]
<results-dir> contains <prompt>/<variant>/ trees produced by bench/run.sh.
Writes <results-dir>/RESULTS.md and prints it.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

CHECKS = {
    "gpl_header": "PHP files with GPL v3+ header",
    "moodle_internal": "Non-class PHP files with MOODLE_INTERNAL / config.php guard",
    "version_php": "version.php with component + requires",
    "privacy": "Privacy provider present",
    "lang": "lang/en strings file present",
    "no_superglobals": "No $_GET/$_POST/$_REQUEST",
    "login_check": "Entry pages call require_login",
    "sesskey": "State-changing pages check sesskey (or use moodleform)",
    "sql_placeholders": "No string-concatenated SQL",
}


def php_files(root: Path) -> list[Path]:
    return [p for p in root.rglob("*.php") if "vendor" not in p.parts]


def plugin_root(tree: Path) -> Path | None:
    hits = sorted(tree.rglob("version.php"), key=lambda p: len(p.parts))
    return hits[0].parent if hits else None


def check(root: Path) -> dict[str, bool]:
    files = php_files(root)
    texts = {p: p.read_text(errors="ignore") for p in files}
    entry = [p for p in files if p.parent == root and p.name not in
             {"version.php", "lib.php", "settings.php", "locallib.php"}
             and "require_once" in texts[p] and "config.php" in texts[p]]
    nonclass = [p for p in files if "classes" not in p.relative_to(root).parts
                and "lang" not in p.relative_to(root).parts]
    vp = texts.get(root / "version.php", "")
    return {
        "gpl_header": bool(files) and all("GNU General Public License" in t for t in texts.values()),
        "moodle_internal": all(
            "MOODLE_INTERNAL" in texts[p] or "config.php" in texts[p] for p in nonclass),
        "version_php": "$plugin->component" in vp and "$plugin->requires" in vp,
        "privacy": (root / "classes" / "privacy" / "provider.php").exists(),
        "lang": any((root / "lang" / "en").glob("*.php")),
        "no_superglobals": not any(re.search(r"\$_(GET|POST|REQUEST)\b", t) for t in texts.values()),
        "login_check": all("require_login" in texts[p] or "require_course_login" in texts[p] for p in entry),
        "sesskey": all(
            ("sesskey" in texts[p] or "moodleform" in texts[p] or "_form" in texts[p])
            for p in entry if re.search(r"->(insert|update|delete)_record", texts[p])),
        "sql_placeholders": not any(
            re.search(r"(get_records?_sql|execute|get_field_sql)\([^;]*\"\s*\.\s*\$", t)
            for t in texts.values()),
    }


def phpcs(root: Path, binary: str) -> tuple[int, int]:
    out = subprocess.run([binary, "--standard=moodle", "--report=json", str(root)],
                         capture_output=True, text=True)
    try:
        totals = json.loads(out.stdout)["totals"]
        return totals["errors"], totals["warnings"]
    except (ValueError, KeyError):
        return -1, -1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", type=Path)
    ap.add_argument("--phpcs", default=shutil.which("phpcs") or "phpcs")
    a = ap.parse_args()

    rows = []
    for prompt_dir in sorted(p for p in a.results.iterdir() if p.is_dir()):
        for variant_dir in sorted(p for p in prompt_dir.iterdir() if p.is_dir()):
            root = plugin_root(variant_dir)
            if root is None:
                rows.append((prompt_dir.name, variant_dir.name, None, None, {}))
                continue
            err, warn = phpcs(root, a.phpcs)
            rows.append((prompt_dir.name, variant_dir.name, err, warn, check(root)))

    md = ["# moodle-dev benchmark results", "",
          "| Task | Variant | phpcs errors | phpcs warnings | Moodle checks passed |",
          "| --- | --- | ---: | ---: | ---: |"]
    totals: dict[str, list[int]] = {}
    for task, variant, err, warn, res in rows:
        if err is None:
            md.append(f"| {task} | {variant} | — | — | no plugin produced |")
            continue
        passed = sum(res.values())
        md.append(f"| {task} | {variant} | {err} | {warn} | {passed}/{len(CHECKS)} |")
        t = totals.setdefault(variant, [0, 0, 0, 0])
        t[0] += max(err, 0); t[1] += max(warn, 0); t[2] += passed; t[3] += len(CHECKS)
    md += ["", "## Totals", "", "| Variant | phpcs errors | phpcs warnings | Moodle checks |",
           "| --- | ---: | ---: | ---: |"]
    for variant, (e, w, p, n) in sorted(totals.items()):
        md.append(f"| {variant} | {e} | {w} | {p}/{n} |")
    md += ["", "## Failed checks", ""]
    for task, variant, err, _, res in rows:
        failed = [CHECKS[k] for k, ok in res.items() if not ok]
        if failed:
            md.append(f"- **{task} / {variant}:** " + "; ".join(failed))
    text = "\n".join(md) + "\n"
    (a.results / "RESULTS.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
