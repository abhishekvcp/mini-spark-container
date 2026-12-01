#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose -f minio-compose.yml down
docker compose -f minio-compose.yml pull
docker compose -f minio-compose.yml up -d --force-recreate
