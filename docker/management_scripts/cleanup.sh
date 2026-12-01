#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

# Removes ONLY this project: containers, its images, and its volumes
# (the MinIO bucket data is deleted). Other Docker projects are untouched.
read -r -p "Delete all mini-spark-container containers, images and data? [y/N] " ok
[[ "$ok" == "y" || "$ok" == "Y" ]] || { echo "Cancelled"; exit 0; }
docker compose -f spark-jupi-compose.yml down -v --rmi local
docker compose -f minio-compose.yml down -v
