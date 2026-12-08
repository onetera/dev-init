#!/usr/bin/env bash
set -eu
project_root=$(cd "${1:?프로젝트 경로가 필요하다}" && pwd)
run_time=${2:-10:00}
script_dir=$(cd "$(dirname "$0")" && pwd)
project_name=$(basename "$project_root" | tr -c 'A-Za-z0-9\n' '-')
unit_name="dev-speed-tune-$project_name"
runner="$project_root/.claude/speed/daily_speed_tune.sh"

mkdir -p "$project_root/.claude/speed"
cp "$script_dir/daily_speed_tune.sh" "$runner"
chmod +x "$runner"

install_systemd() {
  local unit_dir="$HOME/.config/systemd/user"
  mkdir -p "$unit_dir"
  printf '[Unit]\nDescription=%s 매일 개발 속도 점검\n\n[Service]\nType=oneshot\nExecStart=%s %s\nTimeoutStartSec=7200\nEnvironment=PATH=%s\n' \
    "$project_name" "$runner" "$project_root" "$PATH" > "$unit_dir/$unit_name.service"
  printf '[Unit]\nDescription=%s 속도 점검 %s\n\n[Timer]\nOnCalendar=*-*-* %s:00\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n' \
    "$project_name" "$run_time" "$run_time" > "$unit_dir/$unit_name.timer"
  systemctl --user daemon-reload
  systemctl --user enable --now "$unit_name.timer"
  systemctl --user list-timers "$unit_name.timer" --no-pager | head -3
}

install_launchd() {
  local plist="$HOME/Library/LaunchAgents/com.dev-init.$project_name.plist"
  local hour=${run_time%%:*} minute=${run_time##*:}
  mkdir -p "$(dirname "$plist")"
  printf '<?xml version="1.0" encoding="UTF-8"?>\n<plist version="1.0"><dict>\n<key>Label</key><string>com.dev-init.%s</string>\n<key>ProgramArguments</key><array><string>%s</string><string>%s</string></array>\n<key>StartCalendarInterval</key><dict><key>Hour</key><integer>%d</integer><key>Minute</key><integer>%d</integer></dict>\n<key>EnvironmentVariables</key><dict><key>PATH</key><string>%s</string></dict>\n</dict></plist>\n' \
    "$project_name" "$runner" "$project_root" "$((10#$hour))" "$((10#$minute))" "$PATH" > "$plist"
  launchctl unload "$plist" 2>/dev/null || true
  launchctl load "$plist"
  echo "launchd 등록: $plist"
}

case "$(uname -s)" in
  Linux) install_systemd ;;
  Darwin) install_launchd ;;
  *) echo "이 OS($(uname -s))는 타이머 자동 등록을 지원하지 않는다. 직접 실행: $runner $project_root" ;;
esac
