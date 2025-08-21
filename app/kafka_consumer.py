# app/kafka_consumer.py
import asyncio
import json
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from motor.motor_asyncio import AsyncIOMotorClient
from fastapi import FastAPI, HTTPException
from fastapi import FastAPI
# FastAPI app
app = FastAPI()

# MongoDB setup
MONGO_URL = "mongodb://localhost:27017"
mongo_client = AsyncIOMotorClient(MONGO_URL)
db = mongo_client["wallet_db"]
wallet_scores_collection = db["wallet_scores"]

# Kafka setup
KAFKA_BOOTSTRAP = "localhost:9092"
TOPIC_TRANSACTIONS = "wallet-transactions"
TOPIC_SUCCESS = "wallet-scores-success"
TOPIC_FAILURE = "wallet-scores-failure"

producer: AIOKafkaProducer = None
consumer: AIOKafkaConsumer = None
consumer_task: asyncio.Task = None

# Dummy scoring function
def calculate_score(amount: float, status: str) -> int:
    if status == "complete":
        return min(int(amount / 10), 100)
    return int(amount / 20)

async def consume_wallet_transactions():
    global consumer, producer
    consumer = AIOKafkaConsumer(
        TOPIC_TRANSACTIONS,
        bootstrap_servers=KAFKA_BOOTSTRAP,
        group_id="wallet-consumer-group",
        auto_offset_reset="earliest"
    )
    producer = AIOKafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP
    )

    await consumer.start()
    await producer.start()

    try:
        async for msg in consumer:
            try:
                payload = json.loads(msg.value.decode("utf-8"))
                wallet_id = payload.get("wallet_id")
                amount = payload.get("amount")
                status = payload.get("status")

                if not wallet_id or amount is None or not status:
                    raise ValueError("Invalid payload")

                # Compute score
                score = calculate_score(amount, status)
                result = {
                    "wallet_id": wallet_id,
                    "amount": amount,
                    "status": status,
                    "score": score
                }

                # Save to MongoDB
                await wallet_scores_collection.update_one(
                    {"wallet_id": wallet_id},
                    {"$set": result},
                    upsert=True
                )

                # Produce result to success topic
                await producer.send_and_wait(TOPIC_SUCCESS, json.dumps(result).encode("utf-8"))
                print(f"Processed wallet {wallet_id} successfully.")

            except Exception as e:
                # Produce to failure topic
                await producer.send_and_wait(TOPIC_FAILURE, msg.value)
                print(f"Failed processing message: {e}")

    except asyncio.CancelledError:
        print("Consumer task cancelled.")
    finally:
        await consumer.stop()
        await producer.stop()

@app.on_event("startup")
async def startup_event():
    global consumer_task
    loop = asyncio.get_event_loop()
    consumer_task = loop.create_task(consume_wallet_transactions())
    print("Kafka consumer started in background.")

@app.on_event("shutdown")
async def shutdown_event():
    global consumer_task
    if consumer_task:
        consumer_task.cancel()
        try:
            await consumer_task
        except asyncio.CancelledError:
            print("Consumer task cancelled during shutdown.")
    print("Kafka consumer shutdown complete.")

@app.get("/wallet/{wallet_id}")
async def get_wallet_score(wallet_id: str):
    doc = await wallet_scores_collection.find_one({"wallet_id": wallet_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Wallet not found")
    return doc

@app.get("/")
async def root():
    return {"message": "AI Scoring Server is running"}

@app.get("/health")
async def health_check():
    return {"status": "ok"}


