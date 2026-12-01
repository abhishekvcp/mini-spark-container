#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

# Fails if containers are still attached: stop storage and Spark first (or use ./stop_all.sh)
docker compose -f network-compose.yml down
