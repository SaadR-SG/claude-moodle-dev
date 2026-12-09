#!/usr/bin/env bash
# Before/after benchmark: same prompts, Claude Code without vs with moodle-dev.
#
# Usage: bench/run.sh [results-dir]     (default: $TMPDIR/moodle-dev-bench/<date>)
# Needs: Claude Code (CLI or the VS Code extension's bundled binary, logged in), php, composer.
# Output goes outside the repo so the baseline run cannot read the skills.
# Cost: 2 x BENCH_REPS headless Claude Code runs per prompt in bench/prompts/.
#
# Env: BENCH_REPS=3        runs per prompt+variant (default 1)
#      BENCH_JOBS=4        parallel runs (default 2)
#      BENCH_ONLY='0[4-6]' only prompts whose filename matches this glob
#      BENCH_VARIANTS='with-moodle-dev'  run only some variants (default: baseline with-moodle-dev)
#      BENCH_MODEL=...     pin a model; CLAUDE_BIN=/path/to/claude
# Re-running with the same results-dir resumes: finished runs are kept, failed ones
# (e.g. usage limit hit) are redone.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-${TMPDIR:-/tmp}/moodle-dev-bench/$(date +%Y-%m-%d-%H%M)}"
TOOLS="$ROOT/bench/.tools"
MODEL="${BENCH_MODEL:-}"   # e.g. BENCH_MODEL=claude-sonnet-5-5 to pin; empty = CLI default
REPS="${BENCH_REPS:-1}"
JOBS="${BENCH_JOBS:-2}"
ONLY="${BENCH_ONLY:-*}"
VARIANTS="${BENCH_VARIANTS:-baseline with-moodle-dev}"
# Let the plugin's auto-fix hook use the moodle-cs installed for scoring.
export MOODLE_DEV_PHPCBF="${MOODLE_DEV_PHPCBF:-$TOOLS/vendor/bin/phpcbf}"

# Find Claude Code: $CLAUDE_BIN, PATH, native installer, or the VS Code extension's bundled binary.
CLAUDE="${CLAUDE_BIN:-}"
[ -z "$CLAUDE" ] && CLAUDE="$(command -v claude || true)"
[ -z "$CLAUDE" ] && [ -x "$HOME/.local/bin/claude" ] && CLAUDE="$HOME/.local/bin/claude"
if [ -z "$CLAUDE" ]; then
  CLAUDE="$(ls -d "$HOME"/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude 2>/dev/null | sort -V | tail -1 || true)"
fi
[ -n "$CLAUDE" ] && [ -x "$CLAUDE" ] || { echo "Claude Code not found. Install it or set CLAUDE_BIN=/path/to/claude" >&2; exit 1; }
echo "» Using $CLAUDE ($("$CLAUDE" --version))"

if [ ! -x "$TOOLS/vendor/bin/phpcs" ]; then
  echo "» Installing moodle-cs into bench/.tools"
  mkdir -p "$TOOLS"
  [ -f "$TOOLS/composer.json" ] || echo '{}' > "$TOOLS/composer.json"
  composer --working-dir="$TOOLS" config --no-interaction allow-plugins.dealerdirect/phpcodesniffer-composer-installer true
  composer --working-dir="$TOOLS" require --no-interaction -q moodlehq/moodle-cs
fi

run_one() {
  # One headless run. stream-json keeps tool calls, so score.py can see which skills were used.
  local prompt_file="$1" variant="$2" dir="$3"
  rm -rf "$dir"   # only now, when this run starts: never delete queued or finished runs up front
  mkdir -p "$dir"
  local args=(-p "$(cat "$prompt_file")" --permission-mode acceptEdits
              --output-format stream-json --verbose
              --setting-sources project,local)   # skip user settings => no globally enabled plugins
  [ -n "$MODEL" ] && args+=(--model "$MODEL")
  [ "$variant" = "with-moodle-dev" ] && args+=(--plugin-dir "$ROOT")
  echo "» start $(basename "$prompt_file" .txt) / $variant / $(basename "$dir")"
  (cd "$dir" && "$CLAUDE" "${args[@]}" > "$dir/.transcript.jsonl" 2> "$dir/.stderr.txt") \
    || echo "  (claude exited non-zero in $dir; see .stderr.txt)"
  echo "» done  $(basename "$prompt_file" .txt) / $variant / $(basename "$dir")"
}
export -f run_one
export CLAUDE MODEL ROOT

jobs_file="$(mktemp)"
for prompt in "$ROOT"/bench/prompts/$ONLY.txt; do
  [ -f "$prompt" ] || continue
  name="$(basename "$prompt" .txt)"
  for r in $(seq 1 "$REPS"); do
    for variant in $VARIANTS; do
      d="$OUT/$name/$variant/r$r"
      # Resume: skip runs whose final result event is a success (score.py --finished).
      if python3 "$ROOT/bench/score.py" "$d/.transcript.jsonl" --finished; then
        continue
      fi
      printf '%s\t%s\t%s\n' "$prompt" "$variant" "$d" >> "$jobs_file"
    done
  done
done
echo "» $(wc -l < "$jobs_file" | tr -d ' ') runs, $JOBS at a time -> $OUT"
tr '\n' '\0' < "$jobs_file" | xargs -0 -P "$JOBS" -I{} bash -c 'IFS=$'"'"'\t'"'"' read -r p v d <<< "$1"; run_one "$p" "$v" "$d"' _ {}
rm -f "$jobs_file"

python3 "$ROOT/bench/score.py" "$OUT" --phpcs "$TOOLS/vendor/bin/phpcs"
echo "» Results: $OUT/RESULTS.md"
