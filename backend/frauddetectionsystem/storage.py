"""Persist validated transaction events to PostgreSQL."""

import asyncio
import json
import os

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from pydantic import ValidationError
from sqlalchemy import text

from .database import get_sessionmaker
from .repositories.transactions import find_existing_event_ids
from .repositories.users import find_existing_user_ids
from .schemas.transactions_schema import TransactionEvent

VALID_TOPIC = "transactions.validated"
REJECT_TOPIC = "transactions.rejected"

INSERT_TRANSACTION = text(
    """
    INSERT INTO transactions (
        event_id, submitted_by_user_id, account_id, card_id, amount, merchant,
        merchant_category, country_code, transaction_time, relative_time_seconds,
        features, actual_is_fraud, is_fraud, fraud_score, decision, decision_reason
    ) VALUES (
        :event_id, :submitted_by_user_id, :account_id, :card_id, :amount, :merchant,
        :merchant_category, :country_code, :transaction_time, :relative_time_seconds,
        CAST(:features AS JSONB), :actual_is_fraud, :is_fraud,
        :fraud_score, :decision, :decision_reason
    )
    ON CONFLICT (event_id) DO UPDATE
        SET is_fraud = EXCLUDED.is_fraud
        WHERE EXCLUDED.is_fraud IS NOT NULL
          AND transactions.is_fraud IS DISTINCT FROM EXCLUDED.is_fraud
    """
)


async def store_transaction(session, event: TransactionEvent) -> bool:
    """Store one event; return false when it was already present."""
    result = await store_transactions(session, [event])
    return result == 1


async def store_transactions(session, events: list[TransactionEvent]) -> int:
    """Store a batch in one database round trip."""
    if not events:
        return 0
    result = await session.execute(
        INSERT_TRANSACTION,
        [
            {
                "event_id": event.event_id,
                "submitted_by_user_id": event.submitted_by_user_id,
                "account_id": event.account_id,
                "card_id": event.card_id,
                "amount": event.amount,
                "merchant": event.merchant,
                "merchant_category": event.merchant_category,
                "country_code": event.country_code,
                "transaction_time": event.timestamp,
                "relative_time_seconds": event.relative_time_seconds,
                "features": (
                    json.dumps(event.features)
                    if event.features is not None
                    else None
                ),
                "actual_is_fraud": event.actual_is_fraud,
                "is_fraud": event.is_fraud,
                "fraud_score": event.fraud_score,
                "decision": event.decision,
                "decision_reason": event.decision_reason,
            }
            for event in events
        ],
    )
    return result.rowcount


async def flush_batch(consumer, producer, batch) -> None:
    if not batch:
        return

    parsed_events = []
    reject_futures = []
    for message in batch:
        try:
            event = TransactionEvent.model_validate_json(message.value)
        except ValidationError as exc:
            rejected = {
                "errors": [
                    {"field": ".".join(map(str, error["loc"])), "type": error["type"]}
                    for error in exc.errors()
                ]
            }
            reject_futures.append(
                await producer.send(
                    REJECT_TOPIC,
                    key=message.key,
                    value=json.dumps(rejected).encode("utf-8"),
                )
            )
        else:
            parsed_events.append((message, event))

    if parsed_events:
        async with get_sessionmaker()() as session, session.begin():
            submitter_ids = {
                event.submitted_by_user_id
                for _, event in parsed_events
                if event.submitted_by_user_id is not None
            }
            event_ids = {event.event_id for _, event in parsed_events}
            existing_event_ids = (
                await find_existing_event_ids(session, event_ids)
                if submitter_ids
                else set()
            )
            new_events = [
                (message, event)
                for message, event in parsed_events
                if event.event_id not in existing_event_ids
            ]
            user_ids = {
                event.submitted_by_user_id
                for _, event in new_events
                if event.submitted_by_user_id is not None
            }
            existing_user_ids = await find_existing_user_ids(session, user_ids)
            valid_events = []
            for message, event in new_events:
                if (
                    event.submitted_by_user_id is not None
                    and event.submitted_by_user_id not in existing_user_ids
                ):
                    rejected = {
                        "errors": [
                            {
                                "field": "submitted_by_user_id",
                                "type": "unknown_reference",
                            }
                        ]
                    }
                    reject_futures.append(
                        await producer.send(
                            REJECT_TOPIC,
                            key=message.key,
                            value=json.dumps(rejected).encode("utf-8"),
                        )
                    )
                else:
                    valid_events.append(event)
            if reject_futures:
                await asyncio.gather(*reject_futures)
            if valid_events:
                await store_transactions(session, valid_events)
    elif reject_futures:
        await asyncio.gather(*reject_futures)
    await consumer.commit()
    batch.clear()


async def run_storage_consumer() -> None:
    bootstrap_servers = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    consumer = AIOKafkaConsumer(
        VALID_TOPIC,
        bootstrap_servers=bootstrap_servers,
        group_id="transaction-storage",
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
                    await flush_batch(consumer, producer, batch)
                    continue
                batch.append(message)
                if len(batch) >= 250:
                    await flush_batch(consumer, producer, batch)
        finally:
            await consumer.stop()
    finally:
        await producer.stop()


if __name__ == "__main__":
    asyncio.run(run_storage_consumer())
