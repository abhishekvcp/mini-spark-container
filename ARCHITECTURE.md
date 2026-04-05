1. The Shared Network (The Foundation)

Network Name: data-exchange

Type: bridge (External to the Spark file, defined in the MinIO file).

Purpose: This is the "virtual wire" that allows a container named jupyter-abhi to ping a container named minio-storage without knowing its IP address.

2. The Storage Tier (mini_compose.yaml)

This tier provides the "Hard Drive" for your data lake.

Service: minio

Image: minio/minio

Ports: 9000 (Data API), 9001 (Web Console).

Role: The S3-compatible storage server.

Service: createbuckets

Image: minio/mc

Role: A temporary "Setup" container. It runs, talks to minio:9000 over the network, creates the /lakehouse bucket, and then shuts down.

3. The Compute Tier (spark-compose.yml)

This tier provides the "Brain" that processes the data. All three services here use one single image built from your delta-pyspark-jupyter-sql.Dockerfile.

Service: jupyter (The Driver)

Port: 8888 (Your UI).

Role: This is where you write code. It acts as the "Spark Driver," sending instructions to the Master.

Service: spark-master (The Manager)

Ports: 8080 (Web UI), 7077 (Cluster Port).

Role: Decides which workers should handle which pieces of data.

Service: spark-worker-1 (The Laborer)

Role: Executes the actual Java/Python code. It connects to the Master at spark://spark-master:7077.

4. The Data Flow (How it all connects)

When you run a cell in Jupyter to save a Delta table:

Jupyter sends the plan to Spark Master.

Spark Master tells Spark Worker to write the data.

Spark Worker looks at your spark-defaults.conf (which is baked into the image).

The Worker uses the hadoop-aws.jar to open a connection to http://minio:9000.

The data travels over the data-exchange network and lands in the lakehouse bucket.

Summary of Ports & Access

Component	Access via Browser (Mac)	Internal Network Name
Jupyter	localhost:8888	jupyter
Spark Master UI	localhost:8080	spark-master
MinIO Console	localhost:9001	minio-storage
MinIO S3 API	localhost:9000	minio
