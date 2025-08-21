@echo off
REM ===========================================
REM Bitnami Kafka single-node KRaft mode startup
REM ===========================================

echo Stopping and removing any existing Kafka container...
docker rm -f kafka >nul 2>&1

echo Starting Kafka container...
docker run -d --name kafka -p 9092:9092 ^
  -e KAFKA_CFG_PROCESS_ROLES=broker,controller ^
  -e KAFKA_CFG_NODE_ID=1 ^
  -e KAFKA_CFG_LISTENERS=PLAINTEXT://:9092 ^
  -e KAFKA_CFG_ADVERTISED_LISTENERS=PLAINTEXT://localhost:9092 ^
  -e KAFKA_CFG_CONTROLLER_LISTENER_NAMES=PLAINTEXT ^
  -e KAFKA_CFG_CONTROLLER_QUORUM_VOTERS=1@localhost:9092 ^
  bitnami/kafka:latest

echo Waiting for Kafka to start (this may take 20-30 seconds)...
timeout /t 25 >nul

echo Creating topics...
docker exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --create --topic wallet-transactions --bootstrap-server localhost:9092 --replication-factor 1 --partitions 1
docker exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --create --topic wallet-scores-success --bootstrap-server localhost:9092 --replication-factor 1 --partitions 1
docker exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --create --topic wallet-scores-failure --bootstrap-server localhost:9092 --replication-factor 1 --partitions 1

echo Topics created successfully!
docker exec kafka /opt/bitnami/kafka/bin/kafka-topics.sh --list --bootstrap-server localhost:9092
pause
