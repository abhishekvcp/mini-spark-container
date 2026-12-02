# Jupyter + Spark image, used for all three Spark containers (driver, master, worker).
# Pinned base: Spark 3.5.0 / Scala 2.12, multi-arch (native on Apple Silicon).
# Delta Lake 3.2.x is the release line built for Spark 3.5.
FROM jupyter/pyspark-notebook:spark-3.5.0

ARG DELTA_VERSION=3.2.0
ARG HADOOP_AWS_VERSION=3.3.4
ARG AWS_SDK_VERSION=1.12.262

USER root

# 1. Delta + S3A (S3 storage) jars, on Spark's classpath in every container.
#    Downloaded in one RUN step (not ADD <url>) so Docker caches the layer and
#    rebuilds never contact Maven Central; ADD re-checks every URL on every build
#    and gets rate-limited (HTTP 429). Each file is verified against a pinned
#    SHA-256 (matches Maven Central's published SHA-1), so the checksums belong to
#    the versions above: change both together.
#    fetch-jars.sh tries Maven Central first and falls back to Google's mirror of
#    it when Maven Central refuses (CI runners share IPs and get rate-limited).
COPY fetch-jars.sh /tmp/fetch-jars.sh
RUN cd /usr/local/spark/jars && printf '%s\n' \
      "io/delta/delta-spark_2.12/${DELTA_VERSION}/delta-spark_2.12-${DELTA_VERSION}.jar 51d473537d1bc10c81f48b03d8e2a6b604e1b421a70835ec12e917a4245a31d5" \
      "io/delta/delta-storage/${DELTA_VERSION}/delta-storage-${DELTA_VERSION}.jar 58aab63eba7736fea9e03eafb0dde6704a34a70f570c1a69ab8e4012c25a95d4" \
      "org/apache/hadoop/hadoop-aws/${HADOOP_AWS_VERSION}/hadoop-aws-${HADOOP_AWS_VERSION}.jar 53f9ae03c681a30a50aa17524bd9790ab596b28481858e54efd989a826ed3a4a" \
      "com/amazonaws/aws-java-sdk-bundle/${AWS_SDK_VERSION}/aws-java-sdk-bundle-${AWS_SDK_VERSION}.jar 873fe7cf495126619997bec21c44de5d992544aea7e632fdc77adb1a0915bae5" \
    | bash /tmp/fetch-jars.sh \
    && rm /tmp/fetch-jars.sh

# 2. Python packages
#    delta-spark : same version as the jars below
#    deltalake   : Spark-free Delta reader/writer (Delta tables from plain Python)
#    pyarrow     : pinned to a release that supports the base image's NumPy 1.x
#                  (pyarrow 18+ needs NumPy 2 and breaks deltalake / pandas imports)
#    pyiceberg   : Iceberg tables via the RustFS REST catalog (notebook 04);
#                  0.11.x is the newest line that still accepts pyarrow 17
#    boto3       : signs PyIceberg's catalog requests (AWS SigV4)
#    jupysql     : %%sql cells in notebooks
RUN pip install --no-cache-dir \
    delta-spark==${DELTA_VERSION} \
    deltalake==0.25.5 \
    pyarrow==17.0.0 \
    "pyiceberg[pyarrow]==0.11.1" \
    boto3==1.44.3 \
    jupysql \
    duckdb-engine \
    grpcio \
    pandas \
    sqlparse

# 3. Cluster-wide Spark config: S3 storage endpoint, credentials, classpath
COPY spark-defaults.conf /usr/local/spark/conf/spark-defaults.conf

# 4. Permissions: jars readable by everyone, Spark + home owned by the notebook user
RUN chmod 644 /usr/local/spark/jars/*.jar && \
    chown -R jovyan:users /home/jovyan /usr/local/spark

USER jovyan
WORKDIR /home/jovyan/work1
