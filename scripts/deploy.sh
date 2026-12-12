#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
candidate="${1:?Usage: bash scripts/deploy.sh IMAGE}"
env_file="$HOME/.fixdesk-deploy.env"
ready_url=http://127.0.0.1:8080/ready

sudo -v
exec 9>"$HOME/.fixdesk-deploy.lock"
flock -n 9 || { echo "Another FixDesk deploy is running."; exit 1; }

compose() {
  sudo docker compose --env-file "$env_file" -f compose.deploy.yaml "$@"
}

ready() {
  local reply
  reply="$(curl -fsS --max-time 3 "$ready_url" 2>/dev/null)" &&
    [[ "$reply" == '{"status":"ready"}' ]]
}

apply_image() {
  sudo env FIXDESK_IMAGE="$1" docker compose --env-file "$env_file" \
    -f compose.deploy.yaml up -d --no-deps --pull never app
}

wait_ready() {
  for _ in {1..15}; do
    if ready; then return 0; fi
    sleep 2
  done
  return 1
}

running_image() {
  local id
  id="$(compose ps -q app)" && [[ -n "$id" ]] &&
    sudo docker inspect --format '{{.Config.Image}}' "$id"
}

if ! ready || ! previous="$(running_image)"; then
  echo "Start a healthy FixDesk baseline before using this script."
  exit 1
fi

if ! sudo docker image inspect "$candidate" >/dev/null 2>&1; then
  sudo docker pull "$candidate"
fi

if apply_image "$candidate" &&
   [[ "$(running_image)" == "$candidate" ]] && wait_ready; then
  if ! grep -q '^FIXDESK_IMAGE=' "$env_file" ||
     ! sed -i "s|^FIXDESK_IMAGE=.*|FIXDESK_IMAGE=$candidate|" "$env_file"; then
    echo "The new image is healthy, but the restart default was not saved." >&2
    exit 2
  fi
  echo "Deployed: $candidate"
  exit 0
fi

echo "Candidate failed. Restoring $previous"
if apply_image "$previous" &&
   [[ "$(running_image)" == "$previous" ]] && wait_ready; then
  echo "Rollback complete. The original image is ready."
else
  echo "Rollback did not pass readiness. Check the app container logs."
  exit 2
fi
exit 1
