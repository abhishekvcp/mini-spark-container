#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

# Stop in reverse order; MinIO last because it owns the shared network
docker compose -f spark-jupi-compose.yml down
docker compose -f minio-compose.yml down
