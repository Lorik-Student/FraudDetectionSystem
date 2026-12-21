from datetime import datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

TRANSACTION_FIELDS = """
    id, event_id, account_id, card_id, amount, merchant, merchant_category,
    country_code, fraud_score, decision, decision_reason, alert_review, transaction_time,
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
    session: AsyncSession,
    limit: int,
    offset: int,
    actual_is_fraud: bool | None,
    min_amount: float | None = None,
    max_amount: float | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
):
    filters = []
    filter_parameters = {}
    if actual_is_fraud is True:
        filters.append("actual_is_fraud IS TRUE")
    elif actual_is_fraud is False:
        filters.append("actual_is_fraud IS FALSE")
    if min_amount is not None:
        filters.append("amount >= :min_amount")
        filter_parameters["min_amount"] = min_amount
    if max_amount is not None:
        filters.append("amount <= :max_amount")
        filter_parameters["max_amount"] = max_amount
    if start_time is not None:
        filters.append("transaction_time >= :start_time")
        filter_parameters["start_time"] = start_time
    if end_time is not None:
        filters.append("transaction_time <= :end_time")
        filter_parameters["end_time"] = end_time
    filter_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

    count_result = await session.execute(
        text(f"SELECT count(*) AS total FROM transactions {filter_clause}"),
        filter_parameters,
    )
    total = count_result.mappings().one()["total"]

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
        {**filter_parameters, "limit": limit, "offset": offset},
    )
    return {
        "items": [dict(row) for row in result.mappings()],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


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


async def get_transaction_timeseries(session: AsyncSession, hours: int):
    result = await session.execute(
        text(
            """
            WITH anchor AS (
                SELECT date_trunc('hour', max(transaction_time)) AS last_hour
                FROM transactions
            ), buckets AS (
                SELECT generate_series(
                    last_hour - (:hours - 1) * INTERVAL '1 hour',
                    last_hour,
                    INTERVAL '1 hour'
                ) AS hour
                FROM anchor
                WHERE last_hour IS NOT NULL
            )
            SELECT buckets.hour,
                   count(transactions.id) AS transaction_count,
                   count(transactions.id) FILTER (
                       WHERE transactions.actual_is_fraud IS TRUE
                   ) AS actual_fraud_count,
                   count(transactions.id) FILTER (
                       WHERE transactions.is_fraud IS TRUE
                   ) AS predicted_fraud_count
            FROM buckets
            LEFT JOIN transactions
              ON date_trunc('hour', transactions.transaction_time) = buckets.hour
            GROUP BY buckets.hour
            ORDER BY buckets.hour
            """
        ),
        {"hours": hours},
    )
    return [dict(row) for row in result.mappings()]


async def list_alerts(session: AsyncSession, limit: int, offset: int):
    where = "decision IN ('review', 'block') AND alert_review IS NULL"
    count = await session.execute(text(f"SELECT count(*) AS total FROM transactions WHERE {where}"))
    rows = await session.execute(
        text(
            f"""SELECT {TRANSACTION_FIELDS} FROM transactions WHERE {where}
                ORDER BY transaction_time DESC NULLS LAST, id DESC
                LIMIT :limit OFFSET :offset"""
        ),
        {"limit": limit, "offset": offset},
    )
    return {"items": [dict(row) for row in rows.mappings()], "total": count.mappings().one()["total"], "limit": limit, "offset": offset}


async def review_alert(session: AsyncSession, event_id: UUID, outcome: str, user_id: UUID):
    result = await session.execute(
        text(
            """UPDATE transactions SET alert_review = :outcome,
                   alert_reviewed_by = :user_id, alert_reviewed_at = NOW()
               WHERE event_id = :event_id AND decision IN ('review', 'block')
               RETURNING event_id, decision, decision_reason, alert_review,
                         alert_reviewed_at, alert_reviewed_by"""
        ),
        {"event_id": event_id, "outcome": outcome, "user_id": user_id},
    )
    row = result.mappings().one_or_none()
    return dict(row) if row is not None else None
