docker-compose -f minio-compose.yml down -v
#docker-compose -f spark-compose.yml down -v
docker system prune -a --volumes
