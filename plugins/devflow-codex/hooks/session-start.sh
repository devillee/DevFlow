#!/bin/sh
set -eu

case "$1" in
    codex) config_dir=${CODEX_HOME:-"$HOME/.codex"} ;;
    claude) config_dir=${CLAUDE_CONFIG_DIR:-"$HOME/.claude"} ;;
    *) exit 1 ;;
esac

setting="$config_dir/devflow-mode"
if [ -f "$setting" ] && [ "$(tr -d '\r' < "$setting")" = off ]; then
    exit 0
fi

hook_dir=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
cat "$hook_dir/mode-routing.md"
printf 'To enter mode, read `%s/skills/mode/SKILL.md` and follow it from the installed skill directory.\n' "${hook_dir%/*}"
