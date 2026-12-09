#!/usr/bin/env python3
"""Score generated Moodle plugins: phpcs (moodle standard) + Moodle-specific checks.

Usage: bench/score.py <results-dir> [--phpcs path/to/phpcs] [--prompts bench/prompts]
<results-dir> contains <prompt>/<variant>/[rN/] trees produced by bench/run.sh.
Optional bench/prompts/<prompt>.checks adds task-specific checks:
    file: <glob relative to plugin root>     must exist
    match: <regex>                           must appear in some plugin file
    nomatch: <regex>                         must appear in no plugin file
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
    # Namespaced class-only files (classes/, tests/) need no guard; moodle-cs flags one as unneeded.
    nonclass = [p for p in files if "classes" not in p.relative_to(root).parts
                and "lang" not in p.relative_to(root).parts
                and not re.search(r"^namespace\s", texts[p], re.M)]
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


def has_tests(root: Path) -> bool:
    """PHPUnit or Behat tests shipped (Marketplace reviewers look for them)."""
    return any(root.glob("tests/**/*_test.php")) or any(root.glob("tests/behat/*.feature"))


def parse_checks(path: Path) -> list[tuple[str, str]]:
    if not path.exists():
        return []
    out = []
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        kind, _, value = line.partition(":")
        out.append((kind.strip(), value.strip()))
    return out


def run_task_checks(root: Path, checks: list[tuple[str, str]]) -> list[tuple[str, bool]]:
    texts = [p.read_text(errors="ignore") for p in root.rglob("*")
             if p.is_file() and p.suffix in {".php", ".js", ".ts", ".tsx", ".mustache", ".xml"}]
    results = []
    for kind, value in checks:
        if kind == "file":
            ok = any(root.glob(value))
        elif kind == "match":
            ok = any(re.search(value, t) for t in texts)
        elif kind == "nomatch":
            ok = not any(re.search(value, t) for t in texts)
        else:
            continue
        results.append((f"{kind}: {value}", ok))
    return results


def skills_used(transcript: Path) -> list[str]:
    """Skill names invoked in a `claude -p --output-format stream-json` transcript."""
    if not transcript.exists():
        return []
    names: list[str] = []
    for line in transcript.read_text(errors="ignore").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") != "assistant":
            continue
        for block in event.get("message", {}).get("content", []) or []:
            if block.get("type") == "tool_use" and block.get("name") == "Skill":
                name = str(block.get("input", {}).get("skill", "")).split(":")[-1]
                if name and name not in names:
                    names.append(name)
    return names


def run_finished(transcript: Path) -> bool:
    """True if the run ended with a non-error `result` event.

    Only the final result event counts: tool_result blocks inside a good run
    can carry is_error:true (e.g. a blocked shell command).
    """
    if not transcript.exists():
        return False
    last = None
    for line in transcript.read_text(errors="ignore").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "result":
            last = event
    return last is not None and last.get("is_error") is False


def run_dirs(variant_dir: Path) -> list[Path]:
    reps = sorted(p for p in variant_dir.iterdir() if p.is_dir() and re.fullmatch(r"r\d+", p.name))
    return reps or [variant_dir]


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
    ap.add_argument("--prompts", type=Path, default=Path(__file__).resolve().parent / "prompts")
    ap.add_argument("--finished", action="store_true",
                    help="exit 0 if <results> is a transcript of a finished run, else 1")
    a = ap.parse_args()
    if a.finished:
        raise SystemExit(0 if run_finished(a.results) else 1)

    # (task, variant) -> list of per-run dicts
    agg: dict[tuple[str, str], list[dict]] = {}
    failures: list[str] = []
    for prompt_dir in sorted(p for p in a.results.iterdir() if p.is_dir()):
        task_checks = parse_checks(a.prompts / f"{prompt_dir.name}.checks")
        for variant_dir in sorted(p for p in prompt_dir.iterdir() if p.is_dir()):
            for run in run_dirs(variant_dir):
                label = f"{prompt_dir.name} / {variant_dir.name}" + (f" / {run.name}" if run != variant_dir else "")
                used = skills_used(run / ".transcript.jsonl")
                if (run / ".transcript.jsonl").exists() and not run_finished(run / ".transcript.jsonl"):
                    failures.append(f"- **{label}:** run did not finish (usage limit / killed) — excluded")
                    continue
                root = plugin_root(run)
                if root is None:
                    agg.setdefault((prompt_dir.name, variant_dir.name), []).append(
                        {"ok": False, "skills": used})
                    failures.append(f"- **{label}:** no plugin produced")
                    continue
                err, warn = phpcs(root, a.phpcs)
                res = check(root)
                task = run_task_checks(root, task_checks)
                agg.setdefault((prompt_dir.name, variant_dir.name), []).append({
                    "ok": True, "err": max(err, 0), "warn": max(warn, 0),
                    "checks": sum(res.values()), "task": sum(ok for _, ok in task),
                    "task_n": len(task), "skills": used, "tests": has_tests(root),
                })
                failed = [CHECKS[k] for k, ok in res.items() if not ok] + [n for n, ok in task if not ok]
                if failed:
                    failures.append(f"- **{label}:** " + "; ".join(failed))

    def fmt(runs: list[dict]) -> list[str]:
        ok = [r for r in runs if r["ok"]]
        n = len(runs)
        if not ok:
            return ["—", "—", "no plugin", "—", "—", f"0/{n}"]
        task_n = sum(r["task_n"] for r in ok)
        return [
            f"{sum(r['err'] for r in ok) / len(ok):.1f}",
            f"{sum(r['warn'] for r in ok) / len(ok):.1f}",
            f"{sum(r['checks'] for r in ok)}/{len(ok) * len(CHECKS)}",
            f"{sum(r['task'] for r in ok)}/{task_n}" if task_n else "—",
            f"{sum(1 for r in ok if r['tests'])}/{n}",
            f"{sum(1 for r in runs if r['skills'])}/{n}",
        ]

    head = "| {} | phpcs errors (avg) | phpcs warnings (avg) | Moodle checks | Task checks | Runs with tests | Runs using a skill |"
    sep = "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"
    md = ["# moodle-dev benchmark results", "", head.format("Task | Variant"), sep.replace("| --- |", "| --- | --- |", 1)]
    for (task, variant), runs in sorted(agg.items()):
        md.append(f"| {task} | {variant} | " + " | ".join(fmt(runs)) + " |")
    md += ["", "## Totals", "", head.format("Variant"), sep]
    by_variant: dict[str, list[dict]] = {}
    for (_, variant), runs in agg.items():
        by_variant.setdefault(variant, []).extend(runs)
    for variant, runs in sorted(by_variant.items()):
        md.append(f"| {variant} | " + " | ".join(fmt(runs)) + " |")
    md += ["", "## Skills invoked", ""]
    for (task, variant), runs in sorted(agg.items()):
        names = sorted({s for r in runs for s in r["skills"]})
        if names:
            md.append(f"- **{task} / {variant}:** " + ", ".join(names))
    md += ["", "## Failed checks", ""] + failures
    text = "\n".join(md) + "\n"
    (a.results / "RESULTS.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
