#!/usr/bin/env bash
# Works from any folder: the compose files live one level up, in docker/
set -euo pipefail
cd "$(dirname "$0")/.."

# Removes ONLY this project: containers, its images, its volumes (the S3 bucket
# data is deleted) and the shared network. Other Docker projects are untouched.
read -r -p "Delete all mini-spark-container containers, images and data? [y/N] " ok
[[ "$ok" == "y" || "$ok" == "Y" ]] || { echo "Cancelled"; exit 0; }
docker compose -f spark-jupi-compose.yml down -v --rmi all
docker compose -f storage-compose.yml down -v
docker compose -f network-compose.yml down
