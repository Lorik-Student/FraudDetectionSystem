from collections.abc import Mapping
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..schemas.cards_schema import CardReport
from ..security import get_current_user
from ..services.cards import (
    demo_card_tokens,
    list_reported_cards,
    report_card,
    resolve_card_report,
)

router = APIRouter(tags=["cards"])


@router.get("/demo/profiles")
async def read_demo_profiles(user: Annotated[Mapping, Depends(get_current_user)]):
    return demo_card_tokens()


@router.post("/cards/report", status_code=201)
async def create_card_report(
    report: CardReport,
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
):
    try:
        result = await report_card(
            session,
            report.card_id,
            report.reason,
            report.note,
            UUID(str(user["uuid"])),
        )
        await session.commit()
        return result
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail="An active report already exists for this card") from None


@router.get("/cards/blocklist")
async def read_blocklist(
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
    include_resolved: bool = Query(default=False),
):
    return await list_reported_cards(session, include_resolved)


@router.patch("/cards/{card_id}")
async def resolve_report(
    card_id: str,
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
):
    try:
        CardReport(card_id=card_id, reason="stolen")
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid card token") from None
    rows = await resolve_card_report(session, card_id, UUID(str(user["uuid"])))
    await session.commit()
    if not rows:
        raise HTTPException(status_code=404, detail="Active card report not found")
    return rows
