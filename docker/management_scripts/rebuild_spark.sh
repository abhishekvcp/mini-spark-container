#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose -f spark-jupi-compose.yml down
docker compose -f spark-jupi-compose.yml build --pull
docker compose -f spark-jupi-compose.yml up -d --force-recreate
