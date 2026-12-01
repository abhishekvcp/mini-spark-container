#!/usr/bin/env bash
# Starts everything in the right order: MinIO -> Spark + Jupyter
# Works from any folder.
set -euo pipefail
cd "$(dirname "$0")/.."

# One-time cleanup: containers left over from older versions of this project use the
# same container names under a different compose project and would block startup.
# (Data in MinIO's old container was never on a volume, so nothing persistent is lost.)
for pair in minio-storage:lakehouse-storage \
            heavy-jupyter-container:lakehouse-spark \
            heavy-spark-master-container:lakehouse-spark \
            heavy-spark-worker-container:lakehouse-spark; do
  name=${pair%%:*}; want=${pair##*:}
  docker inspect "$name" >/dev/null 2>&1 || continue          # not there: nothing to do
  project=$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}' "$name")
  if [[ "$project" != "$want" ]]; then
    echo "Removing old container $name (from project '${project:-none}')"
    docker rm -f "$name" >/dev/null
  fi
done

# Same for the shared network if an older version created it (only when nothing uses it)
net_project=$(docker network inspect -f '{{ index .Labels "com.docker.compose.project" }}' data-exchange 2>/dev/null || echo "__none__")
if [[ "$net_project" != "__none__" && "$net_project" != "lakehouse-storage" ]]; then
  echo "Removing old network data-exchange (from project '${net_project:-none}')"
  docker network rm data-exchange >/dev/null || echo "  could not remove it; stop containers using it and retry"
fi

management_scripts/start_minio.sh
management_scripts/start_spark.sh
