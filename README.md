# Mini Lakehouse on a Laptop: Spark + Delta Lake + MinIO (Apple Silicon)

A small, Databricks-style data platform that runs entirely in Docker on a MacBook (M1/M2/M3).

A Spark cluster (1 master + 1 worker) and a Jupyter notebook where you write PySpark / SQL. Tables are saved as **Delta Lake** tables to MinIO, a local S3-compatible object store, in one bucket called `lakehouse`.


---

## Prerequisites

- **Docker Desktop** for Mac (Apple silicon), running
- About **8 GB RAM** for Docker (Docker Desktop → Settings → Resources)
- First build downloads ~3 GB of images, so allow 5–10 minutes

---

## Quick start

```bash
cd "<path-to>/mini-spark-container/docker/management_scripts"
./start_all.sh
```

This starts MinIO, then Spark + Jupyter. When it finishes:

| Service | URL | Login |
|---|---|---|
| Jupyter (write Spark code here) | http://localhost:8888 | token `password` |
| Spark master UI | http://localhost:8080 | – |
| Spark job UI (while a job runs) | http://localhost:4040 | – |
| MinIO console (browse files) | http://localhost:9001 | `admin` / `password` |

Stop everything:

```bash
./stop_all.sh
```

Your MinIO data is kept on a Docker volume (`minio-data`), so it survives a stop/start.

---

## Using Spark (Jupyter)

1. Open http://localhost:8888 (token `password`). The whole project folder is mounted as `work1`.
2. Open `notebooks/1-text-pyspark-minio.ipynb` and run the first cell. It creates a Spark session on the cluster, writes a Delta table to `s3a://lakehouse/victory_table`, and reads it back.
3. Open `notebooks/SQL-notebook.ipynb` and run it top to bottom to query the same table with `%%sql` cells.

Minimal code for a new notebook:

```python
from pyspark.sql import SparkSession
from delta import configure_spark_with_delta_pip

builder = (SparkSession.builder
    .appName("my-notebook")
    .master("spark://heavy-spark-master-service:7077")
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog"))
spark = configure_spark_with_delta_pip(builder).getOrCreate()

# write
spark.range(10).write.format("delta").mode("overwrite").save("s3a://lakehouse/my_table")

# SQL
spark.sql("SELECT COUNT(*) FROM delta.`s3a://lakehouse/my_table`").show()
```

Notes:
- Always set `.master("spark://heavy-spark-master-service:7077")`, or Spark runs locally inside Jupyter instead of on the cluster.
- The MinIO endpoint and keys are already set in `docker/build/spark-defaults.conf`, so notebooks don't need S3 settings.
- Use backticks around paths in SQL: ``delta.`s3a://lakehouse/my_table` ``.
- Temp views (`createOrReplaceTempView`) exist only in the notebook that created them.

---

## Scripts (`docker/management_scripts/`)

All scripts work from any folder.

| Script | What it does |
|---|---|
| `start_all.sh` / `stop_all.sh` | Start or stop everything in the right order |
| `start_minio.sh`, `start_spark.sh` | Start one tier (MinIO must be first: it owns the network) |
| `stop_spark.sh`, `stop_minio.sh` | Stop one tier |
| `rebuild_spark.sh` | Rebuild the Spark image after editing its Dockerfile, then restart |
| `rebuild_minio.sh` | Pull the latest MinIO images and restart |
| `cleanup.sh` | Asks first, then deletes **this project's** containers, images and data (the MinIO bucket) |

---

## Tests (`tests/`)

```bash
tests/run_tests.sh static   # fast checks on the files
```

The test cases and their pass criteria are listed in [tests/README.md](tests/README.md). CI runs the same suite on every push and pull request (`.github/workflows/ci.yml`).

---

## Project layout

```
mini-spark-container/
├── notebooks/                             # Jupyter notebooks
│   ├── 1-text-pyspark-minio.ipynb         # Spark writes/reads Delta on MinIO
│   └── SQL-notebook.ipynb                 # %%sql queries
├── docker/
│   ├── minio-compose.yml                  # storage tier + network (project: lakehouse-storage)
│   ├── spark-jupi-compose.yml             # compute tier  (project: lakehouse-spark)
│   ├── build/
│   │   ├── delta-pyspark-jupyter-sql.Dockerfile  # Spark 3.5.0 + Delta 3.2.0 + JupySQL
│   │   └── spark-defaults.conf            # MinIO endpoint/keys for Spark
│   └── management_scripts/                # start/stop/rebuild scripts
├── tests/                                 # pytest suite, see tests/README.md
├── ARCHITECTURE.md
└── README.md
```

## Versions

| Component | Version |
|---|---|
| Spark | 3.5.0 (`jupyter/pyspark-notebook:spark-3.5.0`) |
| Delta Lake (Spark) | 3.2.0 (pip package and jars match) |
| deltalake (Python) | 0.25.5 |
| MinIO | latest |

---

## Troubleshooting

- **"network data-exchange not found"**: start MinIO first (`./start_minio.sh`), or use `./start_all.sh`.
- **"container name already in use"**: leftovers from an older setup. `./start_all.sh` removes them automatically.
- **Spark job hangs on "Initial job has not accepted any resources"**: the worker isn't registered. Check http://localhost:8080 shows 1 worker, then `./rebuild_spark.sh`.
- **Logs from any container**: `docker logs -f <container-name>` (names: `minio-storage`, `heavy-jupyter-container`, `heavy-spark-master-container`, `heavy-spark-worker-container`).

> Credentials here (`admin`/`password`) are for a local lab only. Don't expose these ports outside your laptop.
