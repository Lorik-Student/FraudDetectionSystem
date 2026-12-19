"""Validate Kafka transaction records and route rejects separately."""

import asyncio
import json
import os
from datetime import UTC, datetime

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from pydantic import ValidationError

from .fraud_model import FraudDetector
from .schemas.transactions_schema import TransactionEvent

SOURCE_TOPIC = "transactions"
VALID_TOPIC = "transactions.validated"
REJECT_TOPIC = "transactions.rejected"


def validate_record(
    raw: bytes, detector: FraudDetector | None = None
) -> tuple[str, bytes]:
    """Return the destination topic and serialized output for a Kafka value."""
    try:
        value = json.loads(raw)
        if not isinstance(value, dict):
            raise TypeError("record must be a JSON object")
        transaction = TransactionEvent.model_validate(value)
    except (UnicodeDecodeError, json.JSONDecodeError, ValidationError, TypeError) as exc:
        if isinstance(exc, ValidationError):
            errors = [
                {"field": ".".join(map(str, error["loc"])), "type": error["type"]}
                for error in exc.errors()
            ]
        else:
            errors = [{"type": "invalid_json"}]
        rejected = {
            "received_at": datetime.now(UTC).isoformat(),
            "errors": errors,
        }
        return REJECT_TOPIC, json.dumps(rejected).encode("utf-8")

    accepted = transaction.model_dump(mode="json")
    accepted["is_fraud"] = (
        detector.predict(transaction.amount, transaction.features)
        if detector is not None
        else None
    )
    return VALID_TOPIC, json.dumps(accepted).encode("utf-8")


async def route_batch(consumer, producer, batch, detector: FraudDetector) -> None:
    if not batch:
        return
    deliveries = []
    for message in batch:
        topic, value = validate_record(message.value, detector)
        deliveries.append(
            await producer.send(topic, key=message.key, value=value)
        )
    await asyncio.gather(*deliveries)
    await consumer.commit()
    batch.clear()


async def run_consumer() -> None:
    bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    detector = FraudDetector.load()
    consumer = AIOKafkaConsumer(
        SOURCE_TOPIC,
        bootstrap_servers=bootstrap_servers,
        group_id="transaction-validation",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
    )
    producer = AIOKafkaProducer(bootstrap_servers=bootstrap_servers, acks="all")

    await producer.start()
    try:
        await consumer.start()
        try:
            batch = []
            while True:
                try:
                    message = await asyncio.wait_for(consumer.getone(), timeout=1)
                except TimeoutError:
                    await route_batch(consumer, producer, batch, detector)
                    continue
                batch.append(message)
                if len(batch) >= 500:
                    await route_batch(consumer, producer, batch, detector)
        finally:
            await consumer.stop()
    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(run_consumer())
