# 🚀 Laptop : Distributed Spark & Delta Lakehouse on MinIO (Macbook M1/ARM64)

This project establishes a  distributed Spark cluster using Docker on Laptop.

I tried to replicate  a mini databricks kind of core functionalities
The project spins up a jupyter-notebook with spark python and sql editor , 
A container each for spark master and  worker +  minio container for 
similating aws S3 esque storage 

It is specifically optimized for **Apple Silicon (M1/M2/M3)** and uses **Delta Lake** 
for ACID transactions and **MinIO** as the S3-compatible storage layer.

## 📂 Project Structure
```text
.
├── build/
│   ├── delta-pyspark-jupyter.Dockerfile  # Unified image for Driver, Master, & Worker
│   └── spark-defaults.conf       # System-level Spark/Hadoop configurations
├── notebooks/                    # Persistent storage for .ipynb files
├── spark-compose.yml             # Spark Cluster Orchestration (Master/Worker)
└── minio-compose.yml             # Storage & Bucket Auto-creation

************************************************************************************************************
Prerequisite : INSTALL Docker Desktop on Macbook Apple silicon
***************************************************************************************************************

######################################################

STARTING THE Environment

docker-compose -f minio-compose.yml up -d

docker-compose -f spark-compose.yml up -d

jupyter -> http://localhost:8888  (token = password)
minio - > http://localhost:9001  (admin password)
Spark - > http://localhost:8080/ 


######################################################

STOPPING THE Environment

docker-compose -f spark-compose.yml down && docker-compose -f minio-compose.yml down

# clean the unused images from the environment
docker image prune -f

######################################################

REBUILD Environment when there is change in docker compose files

docker-compose -f spark-compose.yml up -d --build --force-recreate

To truly "pull" the newest version from the internet and bypass your local cache. 
run below commands
docker-compose -f spark-compose.yml build --pull
docker-compose -f spark-compose.yml up -d --force-recreate
######################################################

## pyspark Code Send data to local lakshouse ##

from pyspark.sql import SparkSession
from delta import *

builder = SparkSession.builder \
    .appName("Lakehouse-Test") \
    .master("spark://spark-master:7077") \
    .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension") \
    .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")

spark = configure_spark_with_delta_pip(builder).getOrCreate()

# Write a Delta Table
spark.range(10).write.format("delta").mode("overwrite").save("s3a://lakehouse/my_table")

######################################################

---

## Tests (`tests/`)

```bash
tests/run_tests.sh static   # fast checks on the files
```

The test cases and their pass criteria are listed in [tests/README.md](tests/README.md). CI runs the same suite on every push and pull request (`.github/workflows/ci.yml`).
