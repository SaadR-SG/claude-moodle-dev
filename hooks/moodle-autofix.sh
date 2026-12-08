#!/usr/bin/env bash
# moodle-dev PostToolUse hook: auto-fix Moodle coding style after Claude writes PHP.
#
# After Write/Edit/MultiEdit of a .php file inside a Moodle plugin (a version.php with
# $plugin->component above it), runs `phpcbf --standard=moodle` on that file, then
# `phpcs` to find what phpcbf cannot fix (e.g. missing docblocks) and hands those back
# to Claude to fix.
#
# Needs moodle-cs (phpcs + phpcbf with the "moodle" standard). Looked up in order:
#   $MOODLE_DEV_PHPCBF, vendor/bin/phpcbf in any parent dir (e.g. a Moodle checkout),
#   phpcbf on PATH, ~/.composer/vendor/bin, ~/.config/composer/vendor/bin.
# Without it the hook does nothing.
#
# Env: MOODLE_DEV_AUTOFIX=0         disable entirely
#      MOODLE_DEV_AUTOFIX_REPORT=0  fix formatting only, don't report remaining issues
#
# Never fails the tool call: every problem path exits 0 silently.

set -u

[ "${MOODLE_DEV_AUTOFIX:-1}" = "0" ] && exit 0

input="$(cat)"

# --- locate phpcbf + phpcs with the moodle standard ---------------------------
find_tools() {
  local start="$1" dir candidates=()
  [ -n "${MOODLE_DEV_PHPCBF:-}" ] && candidates+=("$MOODLE_DEV_PHPCBF")
  dir="$start"
  while [ -n "$dir" ] && [ "$dir" != "/" ]; do
    candidates+=("$dir/vendor/bin/phpcbf")
    dir="$(dirname "$dir")"
  done
  local onpath
  onpath="$(command -v phpcbf 2>/dev/null || true)"
  [ -n "$onpath" ] && candidates+=("$onpath")
  candidates+=("$HOME/.composer/vendor/bin/phpcbf" "$HOME/.config/composer/vendor/bin/phpcbf")

  local c cs
  for c in "${candidates[@]}"; do
    [ -x "$c" ] || continue
    cs="$(dirname "$c")/phpcs"
    [ -x "$cs" ] || continue
    if "$cs" -i 2>/dev/null | grep -qw moodle; then
      PHPCBF="$c"
      PHPCS="$cs"
      return 0
    fi
  done
  return 1
}

# --- extract tool_input.file_path (php is guaranteed if phpcbf works; python3 as fallback) ---
file_path=""
if command -v php >/dev/null 2>&1; then
  file_path="$(printf '%s' "$input" | php -r '$d = json_decode(stream_get_contents(STDIN), true); echo is_array($d) ? ($d["tool_input"]["file_path"] ?? "") : "";' 2>/dev/null || true)"
elif command -v python3 >/dev/null 2>&1; then
  file_path="$(printf '%s' "$input" | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))
except Exception: pass' 2>/dev/null || true)"
fi

case "$file_path" in
  *.php) ;;
  *) exit 0 ;;
esac
[ -f "$file_path" ] || exit 0
case "$file_path" in
  */vendor/*|*/node_modules/*|*/.git/*) exit 0 ;;
esac

# --- only inside a Moodle plugin ---------------------------------------------
plugin_root=""
dir="$(dirname "$file_path")"
while [ -n "$dir" ] && [ "$dir" != "/" ]; do
  if [ -f "$dir/version.php" ] && grep -q '\$plugin->component' "$dir/version.php" 2>/dev/null; then
    plugin_root="$dir"
    break
  fi
  dir="$(dirname "$dir")"
done
[ -n "$plugin_root" ] || exit 0

find_tools "$(dirname "$file_path")" || exit 0

# --- fix, then report what is left ---------------------------------------------
before="$(cksum < "$file_path")"
"$PHPCBF" --standard=moodle -q "$file_path" >/dev/null 2>&1 || true
after="$(cksum < "$file_path")"
changed=0
[ "$before" != "$after" ] && changed=1

remaining=""
if [ "${MOODLE_DEV_AUTOFIX_REPORT:-1}" != "0" ]; then
  remaining="$("$PHPCS" --standard=moodle --report=emacs -q --severity=5 "$file_path" 2>/dev/null \
    | grep -E ':[0-9]+:[0-9]+: error' | head -n 15 || true)"
fi

json_escape() {
  printf '%s' "$1" | php -r 'echo json_encode(stream_get_contents(STDIN));' 2>/dev/null \
    || printf '%s' "\"$1\""
}

rel="${file_path#"$plugin_root"/}"
if [ -n "$remaining" ]; then
  count="$(printf '%s\n' "$remaining" | grep -c .)"
  msg="moodle-dev auto-fix: moodle-cs reports $count error(s) in $rel that phpcbf cannot fix automatically. Fix them now:"
  msg="$msg"$'\n'"$(printf '%s\n' "$remaining" | sed "s|^$plugin_root/||")"
  [ "$changed" = 1 ] && msg="$msg"$'\n'"(phpcbf already reformatted this file on disk — re-read it before editing.)"
  printf '{"decision":"block","reason":%s}\n' "$(json_escape "$msg")"
elif [ "$changed" = 1 ]; then
  msg="moodle-dev auto-fix: phpcbf --standard=moodle reformatted $rel on disk (Moodle coding style). re-read the file before editing it again."
  printf '{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":%s}}\n' "$(json_escape "$msg")"
fi
exit 0
