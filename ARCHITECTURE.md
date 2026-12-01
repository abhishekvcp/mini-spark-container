# Architecture

Two Docker Compose projects share one bridge network, `data-exchange`, so containers reach each other by name.

```
                 ┌──────────────── data-exchange network ────────────────┐
                 │                                                        │
  Browser        │   COMPUTE (lakehouse-spark)                            │
  :8888 ─────────┼─▶ heavy-jupyter-container (Spark driver)               │
  :8080 ─────────┼─▶ heavy-spark-master-container ◀─ :7077                │
                 │        │                                               │
                 │        ▼                                               │
                 │   heavy-spark-worker-container                         │
                 │        │  s3a:// (hadoop-aws)                          │
                 │        ▼                                               │
                 │   STORAGE (lakehouse-storage):  minio-storage          │
                 │                                 └─ bucket "lakehouse" ─┼── :9000 API / :9001 console
                 └────────────────────────────────────────────────────────┘
```

## Storage tier: `docker/minio-compose.yml`
- **minio-storage**: S3-compatible object store. Data lives on the `minio-data` volume.
- **createbuckets**: one-shot `mc` container that creates the `lakehouse` bucket, then exits.
- Owns the `data-exchange` network, so it must start first.

## Compute tier: `docker/spark-jupi-compose.yml`
All three containers use one image, `mini-spark-delta:spark3.5.0-delta3.2.0`.
- **heavy-jupyter-container**: Jupyter on :8888, also the Spark driver (job UI :4040).
- **heavy-spark-master-container**: cluster manager, :7077 (cluster), :8080 (UI).
- **heavy-spark-worker-container**: runs the tasks and writes to MinIO.
- `spark-defaults.conf`, built into the image, points `s3a://` at `http://minio-storage:9000`.

## Data layout in the `lakehouse` bucket
| Path | Written by |
|---|---|
| `victory_table/`, `verified_production_table/`, … | `1-text-pyspark-minio.ipynb` (read by `SQL-notebook.ipynb`) |

Every table is Delta format (Parquet files + `_delta_log`).
