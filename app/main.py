import os
from fastapi import FastAPI
from app.services.kafka_service import KafkaService
from app.state import stats

app = FastAPI(title="AI Scoring Server", version="1.0.0")

# --- Config (env-first) ---
KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC_IN = os.getenv("KAFKA_INPUT_TOPIC", "wallet-transactions")
TOPIC_OK = os.getenv("KAFKA_SUCCESS_TOPIC", "wallet-scores-success")
TOPIC_FAIL = os.getenv("KAFKA_FAILURE_TOPIC", "wallet-scores-failure")
GROUP = os.getenv("KAFKA_CONSUMER_GROUP", "ai-scoring-service")

svc = KafkaService(KAFKA_BOOTSTRAP, TOPIC_IN, TOPIC_OK, TOPIC_FAIL, GROUP)

@app.on_event("startup")
async def on_start():
    await svc.start()

@app.on_event("shutdown")
async def on_stop():
    await svc.stop()

@app.get("/")
async def root():
    return {"service": "ai-scoring", "status": "ok"}

@app.get("/api/v1/health")
async def health_check():
    return {"status": "ok"}

@app.get("/api/v1/stats")
async def stats():
    # later you can add real metrics
    return {
        "processed_wallets": 0,
        "success": 0,
        "failures": 0
    }
