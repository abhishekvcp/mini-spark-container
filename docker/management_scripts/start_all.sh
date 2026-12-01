#!/usr/bin/env bash
# Starts everything in the right order: network -> storage (RustFS) -> Spark + Jupyter
# Works from any folder.
set -euo pipefail
cd "$(dirname "$0")/.."

# One-time cleanup: containers left over from older versions of this project
# (MinIO, Airflow) would keep the network busy or clash on ports 9000/9001.
for name in minio-storage airflow-standalone; do
  docker inspect "$name" >/dev/null 2>&1 || continue
  echo "Removing old container $name"
  docker rm -f "$name" >/dev/null
done

# Older versions created data-exchange from the storage project; it now belongs
# to lakehouse-network. Recreate it only if nothing is attached.
net_project=$(docker network inspect -f '{{ index .Labels "com.docker.compose.project" }}' data-exchange 2>/dev/null || echo "__none__")
if [[ "$net_project" != "__none__" && "$net_project" != "lakehouse-network" ]]; then
  echo "Removing old network data-exchange (from project '${net_project:-none}')"
  docker network rm data-exchange >/dev/null || echo "  could not remove it; stop containers using it and retry"
fi

management_scripts/start_network.sh
management_scripts/start_storage.sh
management_scripts/start_spark.sh
