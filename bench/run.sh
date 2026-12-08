#!/usr/bin/env bash
# Before/after benchmark: same prompts, Claude Code without vs with moodle-dev.
#
# Usage: bench/run.sh [results-dir]     (default: $TMPDIR/moodle-dev-bench/<date>)
# Needs: Claude Code (CLI or the VS Code extension's bundled binary, logged in), php, composer.
# Output goes outside the repo so the baseline run cannot read the skills.
# Cost: 2 headless Claude Code runs per prompt in bench/prompts/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-${TMPDIR:-/tmp}/moodle-dev-bench/$(date +%Y-%m-%d-%H%M)}"
TOOLS="$ROOT/bench/.tools"
MODEL="${BENCH_MODEL:-}"   # e.g. BENCH_MODEL=claude-sonnet-5-5 to pin; empty = CLI default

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

run_variant() {
  local prompt_file="$1" variant="$2" dir="$3"
  mkdir -p "$dir"
  local args=(-p "$(cat "$prompt_file")" --permission-mode acceptEdits
              --setting-sources project,local)   # skip user settings => no globally enabled plugins
  [ -n "$MODEL" ] && args+=(--model "$MODEL")
  [ "$variant" = "with-moodle-dev" ] && args+=(--plugin-dir "$ROOT")
  echo "» $(basename "$prompt_file" .txt) / $variant"
  (cd "$dir" && "$CLAUDE" "${args[@]}" > "$dir/.transcript.txt" 2>&1) || echo "  (claude exited non-zero; see .transcript.txt)"
}

for prompt in "$ROOT"/bench/prompts/*.txt; do
  name="$(basename "$prompt" .txt)"
  run_variant "$prompt" baseline "$OUT/$name/baseline"
  run_variant "$prompt" with-moodle-dev "$OUT/$name/with-moodle-dev"
done

python3 "$ROOT/bench/score.py" "$OUT" --phpcs "$TOOLS/vendor/bin/phpcs"
echo "» Results: $OUT/RESULTS.md"
