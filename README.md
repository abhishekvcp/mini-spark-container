# Mini Lakehouse on a Laptop: Spark + Delta Lake + S3 storage (Apple Silicon)

A small, Databricks-style data platform that runs entirely in Docker on a MacBook (M1/M2/M3).

A Spark cluster (1 master + 1 worker) and a Jupyter notebook where you write PySpark / SQL. Tables are saved as **Delta Lake** tables to a local S3-compatible object store, [RustFS](https://github.com/rustfs/rustfs), in one bucket called `lakehouse`. A second bucket, `lakehouse-tables`, is a RustFS *table bucket* with a built-in Iceberg REST catalog, for **Apache Iceberg** tables you look up by name.

> **Why RustFS and not MinIO?** The MinIO community edition is archived (no more images or security fixes). RustFS is an Apache-2.0, S3-compatible drop-in: same ports (9000 API / 9001 console), same `admin` / `password` login, and Spark's `s3a://` and Python `deltalake` work unchanged.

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

This starts the network, then storage (RustFS), then Spark + Jupyter. When it finishes:

| Service | URL | Login |
|---|---|---|
| Jupyter (write Spark code here) | http://localhost:8888 | token `password` |
| Spark master UI | http://localhost:8080 | – |
| Spark job UI (while a job runs) | http://localhost:4040 | – |
| RustFS console (browse files) | http://localhost:9001/rustfs/console/ | `admin` / `password` |

Stop everything:

```bash
./stop_all.sh
```

Your bucket data is kept on a Docker volume (`s3-data`), so it survives a stop/start.

---

## Using Spark (Jupyter)

1. Open http://localhost:8888 (token `password`). The whole project folder is mounted as `work1`.
2. Run the notebooks in order (each one top to bottom):

| Notebook | Purpose |
|---|---|
| `01-spark-delta-s3.ipynb` | **Start here.** Spark session on the cluster; writes `s3a://lakehouse/victory_table`, queries it with SQL and a temp view, then shows Delta append, history and time travel. |
| `02-sql-jupysql.ipynb` | The same table queried in `%%sql` cells (JupySQL), including `DESCRIBE HISTORY` and saving a result to a pandas variable. Needs 01. |
| `03-python-deltalake.ipynb` | Delta Lake from plain Python with `deltalake` (no Spark): write, append, history, time travel, and reading the table Spark wrote in 01. |
| `04-iceberg-table-bucket.ipynb` | **Apache Iceberg** from plain Python with PyIceberg: creates `school.courses` by name in the `lakehouse-tables` table bucket, appends, shows snapshots and time travel, and compares Iceberg with Delta. Independent of 01–03. |

Each Spark notebook ends with `spark.stop()` to give its resources back.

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
- The storage endpoint and keys are already set in `docker/build/spark-defaults.conf`, so notebooks don't need S3 settings.
- Use backticks around paths in SQL: ``delta.`s3a://lakehouse/my_table` ``.
- Temp views (`createOrReplaceTempView`) exist only in the notebook that created them.
- Resource limits apply to every notebook automatically (set in `docker/build/spark-defaults.conf`): **1 core and 1 GB on the worker, 1 GB for the driver**. The worker offers 4 cores / ~2.9 GB, so 2–3 notebooks can run at once. To give one notebook more, add e.g. `.config("spark.cores.max", "2")` to its builder. Call `spark.stop()` when done.
- The Jupyter container is capped at **2 GB** (`mem_limit` in `docker/spark-jupi-compose.yml`). Going over it (e.g. a large `toPandas()`) kills the kernel; restart the kernel and work with less data.

---

## Scripts (`docker/management_scripts/`)

All scripts work from any folder.

| Script | What it does |
|---|---|
| `start_all.sh` / `stop_all.sh` | Start or stop everything in the right order |
| `start_network.sh`, `start_storage.sh`, `start_spark.sh` | Start one tier (in this order) |
| `stop_spark.sh`, `stop_storage.sh`, `stop_network.sh` | Stop one tier (in this order; the network can only go once nothing uses it) |
| `rebuild_spark.sh` | Rebuild the Spark image after editing its Dockerfile, then restart |
| `rebuild_storage.sh` | Re-pull the pinned storage images and restart |
| `cleanup.sh` | Asks first, then deletes **this project's** containers, images, network and data (the bucket) |

---

## Tests (`tests/`)

```bash
tests/run_tests.sh static        # fast checks on the files, no Docker needed
tests/run_tests.sh integration   # starts the stack, runs the live tests, then the restart test
tests/run_tests.sh all           # both
```

The test cases and their pass criteria are listed in [tests/README.md](tests/README.md). CI runs the same suite on every push and pull request (`.github/workflows/ci.yml`).

---

## Project layout

```
mini-spark-container/
├── notebooks/                             # Jupyter notebooks
│   ├── 01-spark-delta-s3.ipynb            # start here: Spark + Delta on S3 storage
│   ├── 02-sql-jupysql.ipynb               # %%sql queries on the same table
│   ├── 03-python-deltalake.ipynb          # Delta with plain Python (no Spark)
│   └── 04-iceberg-table-bucket.ipynb      # Iceberg tables by name, via the table bucket's catalog
├── docker/
│   ├── network-compose.yml                # shared network (project: lakehouse-network)
│   ├── storage-compose.yml                # storage tier, RustFS (project: lakehouse-storage)
│   ├── spark-jupi-compose.yml             # compute tier  (project: lakehouse-spark)
│   ├── build/
│   │   ├── delta-pyspark-jupyter-sql.Dockerfile  # Spark 3.5.0 + Delta 3.2.0 + JupySQL
│   │   └── spark-defaults.conf            # S3 storage endpoint/keys for Spark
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
| PyIceberg | 0.11.1 |
| RustFS | 1.0.6 |
| AWS CLI (bucket setup) | 2.39.7 |

---

## Troubleshooting

- **"network data-exchange not found"**: start the network first (`./start_network.sh`), or use `./start_all.sh`.
- **"container name already in use"** or **port 9000 already allocated**: leftovers from an older setup (e.g. the old `minio-storage` container). `./start_all.sh` removes them automatically.
- **Spark job hangs on "Initial job has not accepted any resources"**: either another notebook's session holds all the cores (check "Running Applications" at http://localhost:8080 and stop that session or its kernel), or the worker isn't registered (check it shows 1 worker, then `./rebuild_spark.sh`).
- **Logs from any container**: `docker logs -f <container-name>` (names: `s3-storage`, `heavy-jupyter-container`, `heavy-spark-master-container`, `heavy-spark-worker-container`).

> Credentials here (`admin`/`password`) are for a local lab only. Don't expose these ports outside your laptop.
