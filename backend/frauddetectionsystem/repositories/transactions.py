from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TRANSACTION_FIELDS = """
    id, event_id, account_id, amount, merchant, transaction_time,
    relative_time_seconds, features, actual_is_fraud, is_fraud
"""


async def find_existing_event_ids(session: AsyncSession, event_ids: set[UUID]) -> set[UUID]:
    if not event_ids:
        return set()
    result = await session.execute(
        text(
            "SELECT event_id FROM transactions "
            "WHERE event_id = ANY(CAST(:event_ids AS UUID[]))"
        ),
        {"event_ids": list(event_ids)},
    )
    return {row["event_id"] for row in result.mappings()}


async def list_transactions(
    session: AsyncSession, limit: int, offset: int, actual_is_fraud: bool | None
):
    filter_clause = ""
    parameters = {"limit": limit, "offset": offset}
    if actual_is_fraud is True:
        filter_clause = "WHERE actual_is_fraud IS TRUE"
    elif actual_is_fraud is False:
        filter_clause = "WHERE actual_is_fraud IS FALSE"

    result = await session.execute(
        text(
            f"""
            SELECT {TRANSACTION_FIELDS}
            FROM transactions
            {filter_clause}
            ORDER BY transaction_time DESC NULLS LAST,
                     relative_time_seconds DESC NULLS LAST, id DESC
            LIMIT :limit OFFSET :offset
            """
        ),
        parameters,
    )
    return [dict(row) for row in result.mappings()]


async def get_transaction(session: AsyncSession, event_id: UUID):
    result = await session.execute(
        text(f"SELECT {TRANSACTION_FIELDS} FROM transactions WHERE event_id = :event_id"),
        {"event_id": event_id},
    )
    row = result.mappings().one_or_none()
    return dict(row) if row is not None else None


async def get_transaction_summary(session: AsyncSession):
    result = await session.execute(
        text(
            """
            SELECT count(*) AS total_transactions,
                   count(*) FILTER (WHERE actual_is_fraud IS NOT NULL) AS labeled_transactions,
                   count(*) FILTER (WHERE actual_is_fraud IS TRUE) AS actual_fraud_count,
                   count(*) FILTER (WHERE actual_is_fraud IS FALSE) AS actual_legitimate_count,
                   count(*) FILTER (WHERE is_fraud IS NOT NULL) AS classified_transactions
            FROM transactions
            """
        )
    )
    return dict(result.mappings().one())
