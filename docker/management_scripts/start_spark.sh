#minio should be started first otherwise spark won't start
docker-compose -f spark-compose.yml up -d
echo "started spark"
