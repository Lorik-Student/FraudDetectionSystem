from datetime import datetime
from uuid import UUID, uuid4

from aiokafka import AIOKafkaProducer
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.transactions import (
    get_transaction,
    get_transaction_summary,
    get_transaction_timeseries,
    list_alerts,
    list_transactions,
    review_alert,
)
from ..schemas.transactions_schema import Transaction


async def publish_transaction(
    producer: AIOKafkaProducer, transaction: Transaction, submitter_id: UUID
) -> dict[str, str]:
    event_id = str(uuid4())
    event = {
        "event_id": event_id,
        "submitted_by_user_id": str(submitter_id),
        "account_id": transaction.account_id,
        "card_id": transaction.card_id,
        "amount": transaction.amount,
        "merchant": transaction.merchant,
        "merchant_category": transaction.merchant_category,
        "country_code": transaction.country_code,
        "timestamp": transaction.timestamp.isoformat(),
        "features": transaction.features,
    }
    await producer.send_and_wait(
        "transactions",
        key=transaction.account_id.encode("utf-8"),
        value=event,
    )
    return {"event_id": event_id, "status": "submitted"}


async def fetch_transactions(
    session: AsyncSession,
    limit: int,
    offset: int,
    actual_is_fraud: bool | None,
    min_amount: float | None = None,
    max_amount: float | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
):
    return await list_transactions(
        session,
        limit,
        offset,
        actual_is_fraud,
        min_amount,
        max_amount,
        start_time,
        end_time,
    )


async def fetch_transaction(session: AsyncSession, event_id: UUID):
    return await get_transaction(session, event_id)


async def fetch_transaction_summary(session: AsyncSession):
    return await get_transaction_summary(session)


async def fetch_transaction_timeseries(session: AsyncSession, hours: int):
    return await get_transaction_timeseries(session, hours)


async def fetch_alerts(session: AsyncSession, limit: int, offset: int):
    return await list_alerts(session, limit, offset)


async def mark_alert(session: AsyncSession, event_id: UUID, outcome: str, user_id: UUID):
    return await review_alert(session, event_id, outcome, user_id)
