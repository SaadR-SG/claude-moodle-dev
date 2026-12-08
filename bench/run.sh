#!/usr/bin/env bash
# Before/after benchmark: same prompts, Claude Code without vs with moodle-dev.
#
# Usage: bench/run.sh [results-dir]     (default: bench/results/<date>)
# Needs: claude (Claude Code CLI, logged in), php, composer.
# Cost: 2 headless Claude Code runs per prompt in bench/prompts/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/bench/results/$(date +%Y-%m-%d)}"
TOOLS="$ROOT/bench/.tools"
MODEL="${BENCH_MODEL:-}"   # e.g. BENCH_MODEL=claude-sonnet-5-5 to pin; empty = CLI default

command -v claude >/dev/null || { echo "claude CLI not found" >&2; exit 1; }

if [ ! -x "$TOOLS/vendor/bin/phpcs" ]; then
  echo "» Installing moodle-cs into bench/.tools"
  mkdir -p "$TOOLS"
  composer --working-dir="$TOOLS" config --no-interaction allow-plugins.dealerdirect/phpcodesniffer-composer-installer true
  composer --working-dir="$TOOLS" require --no-interaction -q moodlehq/moodle-cs
fi

run_variant() {
  local prompt_file="$1" variant="$2" dir="$3"
  mkdir -p "$dir"
  local args=(-p "$(cat "$prompt_file")" --permission-mode acceptEdits
              --setting-sources project,local)   # skip user settings => no globally enabled plugins
  [ -n "$MODEL" ] && args+=(--model "$MODEL")
  [ "$variant" = "with-moodle-dev" ] && args+=(--plugin-dir "$ROOT")
  echo "» $(basename "$prompt_file" .txt) / $variant"
  (cd "$dir" && claude "${args[@]}" > "$dir/.transcript.txt" 2>&1) || echo "  (claude exited non-zero; see .transcript.txt)"
}

for prompt in "$ROOT"/bench/prompts/*.txt; do
  name="$(basename "$prompt" .txt)"
  run_variant "$prompt" baseline "$OUT/$name/baseline"
  run_variant "$prompt" with-moodle-dev "$OUT/$name/with-moodle-dev"
done

python3 "$ROOT/bench/score.py" "$OUT" --phpcs "$TOOLS/vendor/bin/phpcs"
echo "» Results: $OUT/RESULTS.md"
