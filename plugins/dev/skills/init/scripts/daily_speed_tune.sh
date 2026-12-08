#!/usr/bin/env bash
set -u
project_root=${1:?프로젝트 경로가 필요하다}
project_name=$(basename "$project_root")
state_dir="${XDG_STATE_HOME:-$HOME/.local/state}/dev-init/$project_name"
prompt_file="$project_root/.claude/speed/daily_speed_tune_prompt.md"
usage_hook="$HOME/.claude/hooks/usage_gate.sh"
today=$(date +%F)

mkdir -p "$state_dir"
if command -v flock >/dev/null 2>&1; then
  exec 9>"$state_dir/.lock"
  flock -n 9 || exit 0
fi

if [ -x "$usage_hook" ]; then
  gate_message=$(printf '{"hook_event_name":"PreToolUse"}' | "$usage_hook" 2>&1 >/dev/null)
  if [ -n "$gate_message" ]; then
    printf '%s 건너뜀: %s\n' "$today" "$gate_message" >> "$state_dir/skipped.log"
    exit 0
  fi
fi

cd "$project_root" || exit 1
prompt_text=$(sed -e "s|{{today}}|$today|g" -e "s|{{state_dir}}|$state_dir|g" "$prompt_file")
claude -p "$prompt_text" --model opus --permission-mode bypassPermissions \
  > "$state_dir/$today.log" 2>&1
printf '%s 종료 코드 %s\n' "$today" "$?" >> "$state_dir/runs.log"
