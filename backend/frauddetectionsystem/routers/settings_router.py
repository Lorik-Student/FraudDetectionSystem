from collections.abc import Mapping
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..schemas.transactions_schema import RiskThresholds
from ..security import get_current_user
from ..services.risk import get_thresholds, update_thresholds

router = APIRouter(prefix="/settings", tags=["settings"])


class RoleChange(BaseModel):
    role: str = Field(pattern=r"^(analyst|admin)$")


@router.get("/thresholds")
async def read_thresholds(
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
):
    return await get_thresholds(session)


@router.put("/thresholds")
async def change_thresholds(
    thresholds: RiskThresholds,
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    result = await update_thresholds(
        session,
        thresholds.review_threshold,
        thresholds.block_threshold,
        UUID(str(user["uuid"])),
    )
    await session.commit()
    return result


@router.get("/users")
async def list_users(
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    result = await session.execute(
        text("SELECT uuid, username, email, role, created_at FROM users ORDER BY username")
    )
    return [dict(row) for row in result.mappings()]


@router.patch("/users/{user_id}")
async def change_user_role(
    user_id: UUID,
    change: RoleChange,
    session: Annotated[AsyncSession, Depends(db_session)],
    user: Annotated[Mapping, Depends(get_current_user)],
):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin role required")
    existing = await session.execute(
        text("SELECT role FROM users WHERE uuid = :user_id"), {"user_id": user_id}
    )
    existing_user = existing.mappings().one_or_none()
    if existing_user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if change.role == "analyst" and existing_user["role"] == "admin":
        count = await session.execute(
            text("SELECT count(*) AS admins FROM users WHERE role = 'admin' AND uuid <> :user_id"),
            {"user_id": user_id},
        )
        if count.mappings().one()["admins"] == 0:
            raise HTTPException(status_code=409, detail="At least one admin account must remain")
    result = await session.execute(
        text("UPDATE users SET role = :role WHERE uuid = :user_id RETURNING uuid, username, email, role"),
        {"user_id": user_id, "role": change.role},
    )
    row = result.mappings().one_or_none()
    await session.commit()
    return dict(row)
