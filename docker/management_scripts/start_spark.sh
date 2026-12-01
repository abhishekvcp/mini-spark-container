#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

docker network inspect data-exchange >/dev/null 2>&1 || { echo "MinIO is not running. Start it first: ./start_minio.sh"; exit 1; }
docker compose -f spark-jupi-compose.yml up -d --build
echo "Jupyter -> http://localhost:8888  (token: password)"
echo "Spark   -> http://localhost:8080"
