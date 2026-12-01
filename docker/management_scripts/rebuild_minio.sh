docker-compose -f minio-compose.yml down
docker image prune -f
docker-compose -f minio-compose.yml up -d --build --force-recreate

################################################################################3

#Below command just recreate the airflow-webserver image afresh

#Run these 3 commands in order:

#Kill the broken container: docker rm -f airflow-web

#Prune the "bad" image: docker rmi build-airflow-webserver

#docker-compose -f minio-compose.yml up -d --build --force-recreate airflow-webserver

#######################################################################


#docker rm -f airflow-web 
#docker rmi build-airflow-webserver 
#docker-compose -f minio-compose.yml up -d --build --force-recreate airflow-webserver


#docker exec -it airflow-web bash
#find / -name "airflow" -type f 2>/dev/null
