#!/usr/bin/env bash
# Runs one case with Claude Code and the plugin from this repository.
# Usage: evals/run-case.sh CASE OUT_DIR [extra claude args...]
# Writes OUT_DIR/work (the scratch project), OUT_DIR/stream.jsonl, OUT_DIR/before.sha256 and OUT_DIR/after.sha256.
set -euo pipefail
case_dir="$(cd "$(dirname "$0")/$1" && pwd)"
repo="$(cd "$(dirname "$0")/.." && pwd)"
out="$2"; shift 2
mkdir -p "$out/work"
cd "$out/work"
"$case_dir/place-files.sh"
find . -type f -print0 | sort -z | xargs -0 sha256sum > "$out/before.sha256"
prompt="$(cat "$case_dir/prompt.md")"
claude -p "$prompt" \
  --plugin-dir "$repo" \
  --output-format stream-json --verbose \
  --no-session-persistence \
  --permission-mode acceptEdits \
  --allowedTools Read Glob Grep Skill Write Edit Bash \
  --disallowedTools Agent Task WebFetch WebSearch \
  --max-budget-usd "${MAX_BUDGET_USD:-5}" \
  "$@" > "$out/stream.jsonl" 2> "$out/stderr.log" || echo "claude exited $?" >> "$out/stderr.log"
find . -type f -not -path './.git/*' -print0 | sort -z | xargs -0 sha256sum > "$out/after.sha256"
