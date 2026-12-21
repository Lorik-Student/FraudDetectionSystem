from collections.abc import Mapping
from typing import Annotated
from uuid import UUID

from aiokafka import AIOKafkaProducer
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import AwareDatetime
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..schemas.transactions_schema import AlertReview, Transaction
from ..security import get_current_user
from ..services.transactions import (
    fetch_alerts,
    fetch_transaction,
    fetch_transaction_summary,
    fetch_transaction_timeseries,
    fetch_transactions,
    mark_alert,
    publish_transaction,
)

router = APIRouter(tags=["transactions"])


def get_kafka_producer(request: Request) -> AIOKafkaProducer:
    producer = getattr(request.app.state, "kafka_producer", None)
    if producer is None:
        raise HTTPException(status_code=503, detail="Transaction intake is unavailable")
    return producer


@router.post("/transactions", status_code=status.HTTP_202_ACCEPTED)
async def submit_transaction(
    transaction: Transaction,
    producer: Annotated[AIOKafkaProducer, Depends(get_kafka_producer)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
):
    submitter_id = UUID(str(current_user["uuid"]))
    return await publish_transaction(producer, transaction, submitter_id)


@router.get("/transactions")
async def read_transactions(
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    actual_is_fraud: bool | None = None,
    min_amount: Annotated[float | None, Query(ge=0)] = None,
    max_amount: Annotated[float | None, Query(ge=0)] = None,
    start_time: AwareDatetime | None = None,
    end_time: AwareDatetime | None = None,
):
    if min_amount is not None and max_amount is not None and min_amount > max_amount:
        raise HTTPException(status_code=422, detail="min_amount must not exceed max_amount")
    if start_time is not None and end_time is not None and start_time > end_time:
        raise HTTPException(status_code=422, detail="start_time must not be after end_time")
    return await fetch_transactions(
        session,
        limit,
        offset,
        actual_is_fraud,
        min_amount,
        max_amount,
        start_time,
        end_time,
    )


@router.get("/transactions/{event_id}")
async def read_transaction(
    event_id: UUID,
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
):
    transaction = await fetch_transaction(session, event_id)
    if transaction is None:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction


@router.get("/alerts")
async def read_alerts(
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return await fetch_alerts(session, limit, offset)


@router.patch("/alerts/{event_id}")
async def update_alert(
    event_id: UUID,
    review: AlertReview,
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
):
    result = await mark_alert(session, event_id, review.outcome, UUID(str(current_user["uuid"])))
    await session.commit()
    if result is None:
        raise HTTPException(status_code=404, detail="Alert not found")
    return result


@router.get("/stats/summary")
@router.get("/analytics/summary", include_in_schema=False)
async def read_transaction_summary(
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
):
    return await fetch_transaction_summary(session)


@router.get("/stats/timeseries")
async def read_transaction_timeseries(
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
    hours: Annotated[int, Query(ge=1, le=168)] = 24,
):
    return await fetch_transaction_timeseries(session, hours)


@router.get("/model/performance")
async def read_model_performance(
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
):
    from ..services.model_performance import load_model_performance

    try:
        return load_model_performance()
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="Model evaluation report is unavailable") from None
