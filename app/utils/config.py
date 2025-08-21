import os
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseModel):
    # Kafka
    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    kafka_input_topic: str = os.getenv("KAFKA_INPUT_TOPIC", "wallet-transactions")
    kafka_success_topic: str = os.getenv("KAFKA_SUCCESS_TOPIC", "wallet-scores-success")
    kafka_failure_topic: str = os.getenv("KAFKA_FAILURE_TOPIC", "wallet-scores-failure")
    kafka_consumer_group: str = os.getenv("KAFKA_CONSUMER_GROUP", "ai-scoring-service")

    # Mongo
    mongodb_url: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    mongodb_database: str = os.getenv("MONGODB_DATABASE", "ai_scoring")
    mongodb_tokens_collection: str = os.getenv("MONGODB_TOKENS_COLLECTION", "tokens")
    mongodb_thresholds_collection: str = os.getenv(
        "MONGODB_THRESHOLDS_COLLECTION", "protocol-thresholds-percentiles"
    )

    # Server
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    environment: str = os.getenv("ENVIRONMENT", "production")


settings = Settings()
