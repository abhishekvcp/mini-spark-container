#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose -f minio-compose.yml up -d
echo "MinIO   -> http://localhost:9001  (admin / password)"
