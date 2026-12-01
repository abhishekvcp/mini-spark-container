# Jupyter + Spark image, used for all three Spark containers (driver, master, worker).
# Pinned base: Spark 3.5.0 / Scala 2.12, multi-arch (native on Apple Silicon).
# Delta Lake 3.2.x is the release line built for Spark 3.5.
FROM jupyter/pyspark-notebook:spark-3.5.0

ARG DELTA_VERSION=3.2.0
ARG HADOOP_AWS_VERSION=3.3.4
ARG AWS_SDK_VERSION=1.12.262

USER root

# 1. Python packages
#    delta-spark : same version as the jars below
#    deltalake   : Spark-free Delta reader/writer (Delta tables from plain Python)
#    pyarrow     : pinned to a release that supports the base image's NumPy 1.x
#                  (pyarrow 18+ needs NumPy 2 and breaks deltalake / pandas imports)
#    jupysql     : %%sql cells in notebooks
RUN pip install --no-cache-dir \
    delta-spark==${DELTA_VERSION} \
    deltalake==0.25.5 \
    pyarrow==17.0.0 \
    jupysql \
    duckdb-engine \
    grpcio \
    pandas \
    sqlparse

# 2. Delta + S3A (S3 storage) jars, on Spark's classpath in every container
ADD https://repo1.maven.org/maven2/io/delta/delta-spark_2.12/${DELTA_VERSION}/delta-spark_2.12-${DELTA_VERSION}.jar /usr/local/spark/jars/
ADD https://repo1.maven.org/maven2/io/delta/delta-storage/${DELTA_VERSION}/delta-storage-${DELTA_VERSION}.jar /usr/local/spark/jars/
ADD https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/${HADOOP_AWS_VERSION}/hadoop-aws-${HADOOP_AWS_VERSION}.jar /usr/local/spark/jars/
ADD https://repo1.maven.org/maven2/com/amazonaws/aws-java-sdk-bundle/${AWS_SDK_VERSION}/aws-java-sdk-bundle-${AWS_SDK_VERSION}.jar /usr/local/spark/jars/

# 3. Cluster-wide Spark config: S3 storage endpoint, credentials, classpath
COPY spark-defaults.conf /usr/local/spark/conf/spark-defaults.conf

# 4. Permissions: jars readable by everyone, Spark + home owned by the notebook user
RUN chmod 644 /usr/local/spark/jars/*.jar && \
    chown -R jovyan:users /home/jovyan /usr/local/spark

USER jovyan
WORKDIR /home/jovyan/work1
