#minio should be started first otherwise spark won't start
docker-compose -f minio-compose.yml up -d
echo "started minio"

docker-compose -f spark-compose.yml up -d
echo "started spark"
