from collections.abc import Mapping
from typing import Annotated
from uuid import UUID

from aiokafka import AIOKafkaProducer
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..schemas.transactions_schema import Transaction
from ..security import get_current_user
from ..services.transactions import (
    fetch_transaction,
    fetch_transaction_summary,
    fetch_transactions,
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
):
    return await fetch_transactions(session, limit, offset, actual_is_fraud)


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


@router.get("/analytics/summary")
async def read_transaction_summary(
    session: Annotated[AsyncSession, Depends(db_session)],
    current_user: Annotated[Mapping[str, object], Depends(get_current_user)],
):
    return await fetch_transaction_summary(session)
