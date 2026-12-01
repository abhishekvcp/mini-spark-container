#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

docker network inspect data-exchange >/dev/null 2>&1 || { echo "Network is not up. Start it first: ./start_network.sh"; exit 1; }
docker compose -f storage-compose.yml up -d --wait s3-storage
docker compose -f storage-compose.yml up create-buckets
echo "Storage -> http://localhost:9001/rustfs/console/  (admin / password), S3 API on :9000"
