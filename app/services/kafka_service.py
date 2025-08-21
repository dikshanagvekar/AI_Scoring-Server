import asyncio, json, time
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from pydantic import ValidationError
from app.utils.types import WalletMessage, SuccessMessage, FailureMessage, CategorySuccess, CategoryFailure
from app.models.dex_model import score_category
from app.state import stats

class KafkaService:
    def __init__(self, bootstrap, input_topic, success_topic, failure_topic, group_id):
        self.bootstrap = bootstrap
        self.input_topic = input_topic
        self.success_topic = success_topic
        self.failure_topic = failure_topic
        self.group_id = group_id
        self.consumer: AIOKafkaConsumer | None = None
        self.producer: AIOKafkaProducer | None = None
        self._task: asyncio.Task | None = None

    async def start(self):
        self.consumer = AIOKafkaConsumer(
            self.input_topic,
            bootstrap_servers=self.bootstrap,
            group_id=self.group_id,
            enable_auto_commit=True,
            auto_offset_reset="earliest",
            value_deserializer=lambda v: v  # raw bytes
        )
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.bootstrap,
            value_serializer=lambda v: v  # bytes in
        )
        await self.consumer.start()
        await self.producer.start()
        self._task = asyncio.create_task(self._consume_loop())

    async def stop(self):
        if self._task:
            self._task.cancel()
            with asyncio.CancelledError:
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
        if self.consumer:
            await self.consumer.stop()
        if self.producer:
            await self.producer.stop()

    async def _consume_loop(self):
        assert self.consumer and self.producer
        async for msg in self.consumer:
            t0 = time.perf_counter()
            try:
                payload = json.loads(msg.value.decode("utf-8"))
                wm = WalletMessage.model_validate(payload)

                results_success = []
                for cat in wm.data:
                    if cat.protocolType != "dexes":
                        continue
                    score, features = score_category(cat.model_dump())
                    results_success.append(CategorySuccess(
                        category="dexes",
                        score=round(score, 2),
                        transaction_count=len(cat.transactions),
                        features=features
                    ))

                z = sum(cs.score for cs in results_success) / max(1, len(results_success))
                processing_ms = int((time.perf_counter() - t0) * 1000)

                out = SuccessMessage(
                    wallet_address=wm.wallet_address,
                    zscore=f"{z:.18f}",
                    timestamp=payload.get("data", [{}])[0].get("transactions", [{}])[0].get("timestamp", int(time.time())),
                    processing_time_ms=processing_ms,
                    categories=results_success
                )
                await self.producer.send_and_wait(self.success_topic, out.model_dump_json().encode("utf-8"))
                stats.mark_success(processing_ms)
            except ValidationError as ve:
                await self._send_failure("Validation error", msg.value, t0, ve)
            except json.JSONDecodeError as je:
                await self._send_failure("Invalid JSON", msg.value, t0, je)
            except Exception as e:
                await self._send_failure("Processing error", msg.value, t0, e)

    async def _send_failure(self, reason: str, raw: bytes, t0: float, exc: Exception):
        processing_ms = int((time.perf_counter() - t0) * 1000)
        # Try extracting wallet address / txn count best-effort
        wallet_address = "unknown"
        tx_count = 0
        try:
            obj = json.loads(raw.decode("utf-8"))
            wallet_address = obj.get("wallet_address", "unknown")
            if obj.get("data"):
                tx_count = len(obj["data"][0].get("transactions", []))
        except Exception:
            pass
        fm = FailureMessage(
            wallet_address=wallet_address,
            error=f"{reason}: {exc}",
            timestamp=int(time.time()),
            processing_time_ms=processing_ms,
            categories=[CategoryFailure(category="dexes", error=str(exc), transaction_count=tx_count)]
        )
        assert self.producer
        await self.producer.send_and_wait(self.failure_topic, fm.model_dump_json().encode("utf-8"))
        stats.mark_failure(processing_ms)
