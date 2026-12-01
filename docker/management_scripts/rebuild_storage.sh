#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose -f storage-compose.yml down
docker compose -f storage-compose.yml pull
"$(dirname "$0")/start_storage.sh"
