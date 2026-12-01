#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

# Stop in reverse order; the network last because everything is attached to it
docker compose -f spark-jupi-compose.yml down
docker compose -f storage-compose.yml down
docker compose -f network-compose.yml down
