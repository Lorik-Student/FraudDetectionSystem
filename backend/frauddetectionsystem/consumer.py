"""Validate Kafka transaction records and route rejects separately."""

import asyncio
import json
import os
from datetime import UTC, datetime

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from pydantic import ValidationError
from sqlalchemy import text

from .database import get_sessionmaker
from .fraud_model import FraudDetector
from .schemas.transactions_schema import TransactionEvent

SOURCE_TOPIC = "transactions"
VALID_TOPIC = "transactions.validated"
REJECT_TOPIC = "transactions.rejected"


def validate_record(
    raw: bytes,
    detector: FraudDetector | None = None,
    blocked_cards: dict[str, str] | None = None,
    thresholds: tuple[float, float] | None = None,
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
    block_reason = (blocked_cards or {}).get(transaction.card_id or "")
    if block_reason:
        accepted.update(
            is_fraud=True,
            decision="block",
            decision_reason=(
                "card reported stolen"
                if block_reason == "stolen"
                else f"card reported {block_reason}"
            ),
        )
        return VALID_TOPIC, json.dumps(accepted).encode("utf-8")
    if detector is None:
        score = None
    elif hasattr(detector, "score"):
        score = detector.score(transaction.amount, transaction.features)
    else:
        prediction = detector.predict(transaction.amount, transaction.features)
        score = None if prediction is None else float(prediction)
    accepted["fraud_score"] = score
    accepted["is_fraud"] = (
        bool(score >= getattr(detector, "threshold", 0.5))
        if score is not None and detector
        else None
    )
    if score is None:
        accepted["decision"] = None
        accepted["decision_reason"] = None
    else:
        review_threshold, block_threshold = thresholds or (
            getattr(detector, "threshold", 0.5),
            1.0,
        )
        if score >= block_threshold:
            accepted["decision"] = "block"
            accepted["decision_reason"] = "model score exceeded block threshold"
        elif score >= review_threshold:
            accepted["decision"] = "review"
            accepted["decision_reason"] = "model score exceeded review threshold"
        else:
            accepted["decision"] = "approve"
            accepted["decision_reason"] = None
    return VALID_TOPIC, json.dumps(accepted).encode("utf-8")


async def processing_rules(card_ids: set[str]) -> tuple[dict[str, str], tuple[float, float]]:
    async with get_sessionmaker()() as session:
        blocked_cards = {}
        if card_ids:
            result = await session.execute(
                text(
                    """SELECT card_id, report_reason FROM card_blocklist
                       WHERE card_id = ANY(CAST(:card_ids AS TEXT[])) AND resolved_at IS NULL"""
                ),
                {"card_ids": list(card_ids)},
            )
            blocked_cards = {row["card_id"]: row["report_reason"] for row in result.mappings()}
        result = await session.execute(
            text("SELECT review_threshold, block_threshold FROM risk_thresholds WHERE id = 1")
        )
        row = result.mappings().one()
        return blocked_cards, (row["review_threshold"], row["block_threshold"])


async def route_batch(consumer, producer, batch, detector: FraudDetector) -> None:
    if not batch:
        return
    card_ids = set()
    for message in batch:
        try:
            value = json.loads(message.value)
            if isinstance(value, dict) and isinstance(value.get("card_id"), str):
                card_ids.add(value["card_id"])
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
    blocked_cards, thresholds = await processing_rules(card_ids)
    deliveries = []
    for message in batch:
        topic, value = validate_record(message.value, detector, blocked_cards, thresholds)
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
