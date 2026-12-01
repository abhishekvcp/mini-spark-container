docker-compose -f spark-compose.yml down
docker image prune -f
docker-compose -f spark-compose.yml up -d --build --force-recreate
