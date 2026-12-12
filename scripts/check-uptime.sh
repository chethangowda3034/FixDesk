#!/usr/bin/env bash
set -euo pipefail
state="${STATE_DIRECTORY:?Run via fixdesk-monitor.service}/status"
previous=unknown
if [[ -f "$state" ]]; then previous="$(cat "$state")"; fi
if response="$(curl -fsS --max-time 3 http://127.0.0.1:8080/ready 2>/dev/null)" &&
   [[ "$response" == '{"status":"ready"}' ]]; then
  current=ready
else
  current=down
fi
if [[ "$current" != "$previous" ]]; then
  case "$previous:$current" in
    *:down) printf '<3>FixDesk DOWN: /ready did not pass\n' ;;
    down:ready) echo "FixDesk RECOVERED: /ready passed" ;;
    *) echo "FixDesk READY: monitor started" ;;
  esac
  printf '%s\n' "$current" > "$state"
fi
