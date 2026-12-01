# Architecture

Three Docker Compose projects share one bridge network, `data-exchange`, so containers reach each other by name.

```
                 ┌──────────── data-exchange network (lakehouse-network) ────────────┐
                 │                                                                    │
  Browser        │   COMPUTE (lakehouse-spark)                                        │
  :8888 ─────────┼─▶ heavy-jupyter-container (Spark driver)                           │
  :8080 ─────────┼─▶ heavy-spark-master-container ◀─ :7077                            │
                 │        │                                                           │
                 │        ▼                                                           │
                 │   heavy-spark-worker-container                                     │
                 │        │  s3a:// (hadoop-aws)                                      │
                 │        ▼                                                           │
                 │   STORAGE (lakehouse-storage):  s3-storage (RustFS)                │
                 │                                 └─ bucket "lakehouse" ───────────┼── :9000 API / :9001/rustfs/console/
                 └────────────────────────────────────────────────────────────────────┘
```

Start order: network → storage → compute (`start_all.sh` does this). Stop order is the reverse.

## Network: `docker/network-compose.yml`
- Owns the `data-exchange` bridge network.
- Compose only creates a network for a service that uses it, so **network-init** (a `busybox` container) attaches, runs `true` and exits. The network stays until `stop_network.sh` / `stop_all.sh`.
- Storage and compute declare it as `external: true`, so they can be started, stopped and rebuilt independently.

## Storage tier: `docker/storage-compose.yml`
- **s3-storage**: RustFS, an S3-compatible object store (Apache-2.0), replacing the archived MinIO community edition. Data lives on the `s3-data` volume. Pinned to `rustfs/rustfs:1.0.6`.
- **create-buckets**: one-shot `amazon/aws-cli` container that waits for storage to be healthy, creates the `lakehouse` bucket if missing, then exits.
- The container name `s3-storage` is engine-neutral: swapping RustFS for another S3 server only changes this file.

## Compute tier: `docker/spark-jupi-compose.yml`
All three containers use one image, `mini-spark-delta:spark3.5.0-delta3.2.0`.
- **heavy-jupyter-container**: Jupyter on :8888, also the Spark driver (job UI :4040).
- **heavy-spark-master-container**: cluster manager, :7077 (cluster), :8080 (UI).
- **heavy-spark-worker-container**: runs the tasks and writes to S3 storage.
- `spark-defaults.conf`, built into the image, points `s3a://` at `http://s3-storage:9000`.
- Resource limits, also in `spark-defaults.conf`: each notebook's Spark session gets 1 core and 1 GB on the worker plus a 1 GB driver, so 2–3 notebooks can share the worker. The Jupyter container has a hard 2 GB memory cap (`mem_limit`).

## Data layout in the `lakehouse` bucket
| Path | Written by |
|---|---|
| `victory_table/` | `01-spark-delta-s3.ipynb` (read by 02 and 03) |
| `light_delta_python/` | `03-python-deltalake.ipynb` |

Every table is Delta format (Parquet files + `_delta_log`), so Spark and plain Python (`deltalake`) can each read what the other wrote.
