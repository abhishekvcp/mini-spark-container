# Test suite

Run from the repository root (creates `.venv-tests/` with pytest on first use):

```bash
tests/run_tests.sh static        # no Docker stack needed
tests/run_tests.sh integration   # starts the stack, then live, notebook and restart tests
tests/run_tests.sh all           # both
```

## Merge gate

A change may be merged into `main` only when:

1. Every test below passes: zero failures, zero errors, nothing skipped without a written reason.
2. After the merge, `main` has exactly the files that were tested on the branch (`git diff <branch> main` is empty) and the static suite passes on `main`. If the merge changed anything, the full suite runs again on `main`.
3. Before a release tag, the full suite passes from a clean slate (images rebuilt, data volumes removed).

## Test cases and pass criteria

### static (`pytest -m static`)

| File | Test | Pass criteria |
|---|---|---|
| `test_static_baseline.py` | Compose files valid | `docker compose config` succeeds for every `docker/*compose*.yml` |
| `test_static_baseline.py` | Shell scripts parse | `bash -n` passes for every script, including `docker/build/*.sh` |
| `test_static_baseline.py` | Shellcheck | no error-level findings in any script |
| `test_static_baseline.py` | Notebooks valid | every tracked notebook is valid JSON, nbformat 4 |
| `test_static_line_endings.py` | Unix line endings | `.gitattributes` sets `* text=auto eol=lf`; key scripts and configs resolve to `eol=lf`; no tracked file is committed with CRLF |
| `test_static_dockerfile.py` | No remote ADD | the Dockerfile has no `ADD http(s)://` (those re-check Maven Central on every build) |
| `test_static_dockerfile.py` | Pinned jar checksums | each of the 4 jars is listed for `fetch-jars.sh` in a cached `RUN` step with a pinned SHA-256, verified by `sha256sum -c` |
| `test_static_dockerfile.py` | Fallback source | `fetch-jars.sh` tries Maven Central first, then Google's mirror of Maven Central |
| `test_static_limits.py` | Spark limits | `spark.cores.max 1`, `spark.executor.cores 1`, `spark.executor.memory 1g`, `spark.driver.memory 1g` in `spark-defaults.conf` |
| `test_static_limits.py` | Jupyter cap | `mem_limit: 2g` on the Jupyter service |
| `test_static_limits.py` | No overrides | no notebook sets `spark.cores.max` |
| `test_static_no_airflow.py` | No Airflow | no Airflow files or `dags/` tracked; no file mentions Airflow (except the old-container cleanup in `start_all.sh`) |
| `test_static_notebooks.py` | Notebook set | exactly `01-spark-delta-s3`, `02-sql-jupysql`, `03-python-deltalake`, `04-iceberg-table-bucket`, all listed in the README |
| `test_static_notebooks.py` | Saved clean | no code cell has outputs or an execution count |
| `test_static_notebooks.py` | Purpose header | first cell is markdown starting `# 0N ` and contains **Purpose:** |
| `test_static_notebooks.py` | No runtime downloads | no notebook, README or script uses `configure_spark_with_delta_pip` or `spark.jars.packages` (the jars are in the image) |
| `test_static_storage.py` | Images pinned | every `image:` / `FROM` has an explicit version tag; none is `latest` |
| `test_static_storage.py` | No MinIO | no MinIO image and no MinIO reference under `docker/` (except `start_all.sh` cleanup) |
| `test_static_storage.py` | Network ownership | `network-compose.yml` owns `data-exchange`; storage and Spark join it as external |
| `test_static_storage.py` | Spark endpoint | `spark-defaults.conf` points `s3a://` at `http://s3-storage:9000` |

### integration (`pytest -m integration`)

| File | Test | Pass criteria |
|---|---|---|
| `test_image.py` | Pinned packages | pyarrow 17.0.0, deltalake 0.25.5, delta-spark 3.2.0, pyiceberg 0.11.1, boto3 1.44.3; NumPy 1.x |
| `test_image.py` | Imports | `numpy`, `pyarrow`, `pandas`, `deltalake`, `pyiceberg`, `boto3` import together in the Jupyter container |
| `test_fetch_jars.py` | Fallback works | with the first source unreachable, `fetch-jars.sh` gets the jar from the next source and keeps it |
| `test_fetch_jars.py` | Checksum enforced | a wrong pinned SHA-256 is rejected from every source: exit non-zero, no file left behind |
| `test_infra.py` | Network | `data-exchange` exists and belongs to compose project `lakehouse-network` |
| `test_infra.py` | Storage health | `s3-storage` health status is `healthy` |
| `test_infra.py` | Bucket | bucket `lakehouse` exists |
| `test_infra.py` | Table bucket | bucket `lakehouse-tables` exists and RustFS reports it `enabled` as an `iceberg-rest` table bucket |
| `test_infra.py` | S3 round trip | an object can be put, listed, read back byte-for-byte and deleted |
| `test_infra.py` | Idempotent start | running `start_storage.sh` again exits 0 and the bucket is still there |
| `test_infra.py` | Web UIs | Jupyter API, Spark master UI and RustFS console return HTTP 200 within 60 s |
| `test_infra.py` | Spark cluster | exactly 1 ALIVE worker, master ALIVE, at least 2 cores offered |
| `test_resources.py` | Container cap | Jupyter container memory limit is exactly 2 GiB |
| `test_resources.py` | Per-session limits | two sessions run at the same time, each with exactly 1 core and 1024 MB; both released afterwards |

### e2e (`pytest -m e2e`)

| File | Test | Pass criteria |
|---|---|---|
| `test_notebooks_e2e.py` | 01 runs | no errors in 5 min; 10 rows written, 15 after append, time travel shows 10 |
| `test_notebooks_e2e.py` | 02 runs | no errors; aggregation shows `created` 10 (ids 0–9) and `appended` 5 (ids 10–14) |
| `test_notebooks_e2e.py` | 03 runs | no errors; 2 rows then 4 after append; reads Spark's table (10 created, 5 appended) |
| `test_notebooks_e2e.py` | 04 runs | no errors; `school.courses` created in `lakehouse-tables`; 2 rows then 3; time travel to the first snapshot shows 2; table listed and loaded by name |
| `test_notebooks_e2e.py` | Offline Spark start | after all notebooks ran, Spark's Ivy cache in Jupyter holds no jars: nothing was downloaded at session start |
| `test_notebooks_e2e.py` | Sessions released | no Spark application left running afterwards |

### lifecycle (`pytest -m lifecycle`)

| File | Test | Pass criteria |
|---|---|---|
| `test_lifecycle.py` | Clean stop | `stop_all.sh` exits 0, no `lakehouse-*` containers remain, network removed |
| `test_lifecycle.py` | Restart | `start_all.sh` exits 0 and Jupyter answers within 2 min |
| `test_lifecycle.py` | Persistence | an object written before the stop reads back unchanged after the restart |
