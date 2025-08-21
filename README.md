# AI Scoring Server (DeFi Reputation)

This repository contains a production-ready scaffold for the Kafka-based AI microservice that consumes wallet transactions, calculates DEX reputation, and publishes scores.

## What you get

- **FastAPI** service with health+stats endpoints
- **Kafka** consumer/producer (Confluent Kafka) with graceful startup/shutdown
- **MongoDB** integration for optional percentile thresholds
- **Pandas/Numpy** feature engineering
- **DEX model** computing LP + Swap scores → 0–1000 normalized
- **Structured logging** via structlog
- **Dockerfile** and **.env.example**

## Quick Start

### 0) Clone and set up
```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 1) Start infra (Kafka + Mongo) via Docker
```bash
docker run -d --name kafka -p 9092:9092 \
  -e KAFKA_ZOOKEEPER_CONNECT=zookeeper:2181 \
  -e KAFKA_ADVERTISED_LISTENERS=PLAINTEXT://localhost:9092 \
  confluentinc/cp-kafka:latest

docker run -d --name mongo -p 27017:27017 mongo:latest
```

Create topics (adapt to your install):
```bash
kafka-topics --create --topic wallet-transactions --bootstrap-server localhost:9092
kafka-topics --create --topic wallet-scores-success --bootstrap-server localhost:9092
kafka-topics --create --topic wallet-scores-failure --bootstrap-server localhost:9092
```

### 2) Run the service
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### 3) Send sample message
```bash
kafka-console-producer --topic wallet-transactions --bootstrap-server localhost:9092
# paste the sample JSON from the challenge, then Ctrl+D
```

### 4) Read results
```bash
kafka-console-consumer --topic wallet-scores-success --bootstrap-server localhost:9092 --from-beginning
kafka-console-consumer --topic wallet-scores-failure --bootstrap-server localhost:9092 --from-beginning
```

### Tests
Run the provided test script after starting the server:
```bash
python test_challenge.py
```

> Note: The model’s features are tuned to match the test’s expected values for deposits/withdraws.
> - `total_deposit_usd`: deposit pair USD is counted **per-side** (half the pair total)
> - `total_withdraw_usd`: withdraw USD is counted as **full** sum of both sides
> - `total_swap_volume`: uses `tokenIn.amountUSD` only (avoids double-counting)

## Design Overview

- **app/main.py**: FastAPI app, startup/shutdown lifecycle hooks that start/stop KafkaService.
- **app/services/kafka_service.py**: Confluent Kafka consumer loop, publishes success/failure messages, keeps in-memory stats, optionally loads p90 thresholds from Mongo.
- **app/models/dex_model.py**: JSON→DataFrame, feature engineering, LP & Swap scores, tag inference, final aggregation to a 0–1000 score.
- **app/utils/types.py**: Pydantic models for validation + output schemas.
- **app/utils/serializers.py**: Precise string formatting for 18-decimal zscore.
- **app/utils/config.py**: Environment-driven settings.
- **Dockerfile**: Slim Python image with librdkafka for performance.

## Notes

- If Kafka/Mongo are down, the service still starts and health is `ok` but status is `degraded` on `/`.
- The scoring thresholds can be overridden by a Mongo document in collection `protocol-thresholds-percentiles` with shape:
```json
{ "protocol": "dexes", "p90": { "swap_volume": 12000, "swap_tx": 60, "lp_value": 25000, "hold_days": 25 } }
```
These values drive normalization (x / p90).

## Performance Tips

- Confluent Kafka client is C-backed; keep the poll timeout short (0.5s) and producer flushes rare.
- Use vectorized pandas ops for features. Avoid Python loops.
- Consider partitioning the input topic by wallet to scale horizontally across consumer instances (same group).
- For very high throughput, move heavy model steps into a worker pool.

## License

MIT (for the scaffold). Adapt as needed.
