from uuid import UUID, uuid4

from aiokafka import AIOKafkaProducer
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.transactions import (
    get_transaction,
    get_transaction_summary,
    list_transactions,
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
        "amount": transaction.amount,
        "merchant": transaction.merchant,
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
    session: AsyncSession, limit: int, offset: int, actual_is_fraud: bool | None
):
    return await list_transactions(session, limit, offset, actual_is_fraud)


async def fetch_transaction(session: AsyncSession, event_id: UUID):
    return await get_transaction(session, event_id)


async def fetch_transaction_summary(session: AsyncSession):
    return await get_transaction_summary(session)
