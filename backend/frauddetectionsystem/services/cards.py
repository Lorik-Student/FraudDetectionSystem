"""Card token and blocklist operations."""

import hashlib
import hmac
import os
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

DEMO_PROFILES = ("Everyday", "Travel", "Online")


def demo_card_tokens() -> list[dict[str, str]]:
    secret = os.environ.get("CARD_TOKEN_SECRET") or os.environ.get("SECRET_KEY", "")
    if len(secret) < 32:
        raise RuntimeError("Card token secret is not configured")
    return [
        {
            "label": label,
            "card_id": "card_" + hmac.new(
                secret.encode(), f"demo-profile:{label}".encode(), hashlib.sha256
            ).hexdigest(),
        }
        for label in DEMO_PROFILES
    ]


async def report_card(
    session: AsyncSession,
    card_id: str,
    reason: str,
    note: str | None,
    reporter_id: UUID,
):
    result = await session.execute(
        text(
            """INSERT INTO card_blocklist (card_id, report_reason, report_note, reported_by_user_id)
               VALUES (:card_id, :reason, :note, :reporter_id)
               RETURNING id, card_id, report_reason, report_note, reported_at"""
        ),
        {"card_id": card_id, "reason": reason, "note": note, "reporter_id": reporter_id},
    )
    return dict(result.mappings().one())


async def list_reported_cards(session: AsyncSession, include_resolved: bool):
    clause = "" if include_resolved else "WHERE resolved_at IS NULL"
    result = await session.execute(
        text(
            f"""SELECT id, card_id, report_reason, report_note, reported_at, resolved_at
                FROM card_blocklist {clause} ORDER BY reported_at DESC"""
        )
    )
    return [dict(row) for row in result.mappings()]


async def resolve_card_report(session: AsyncSession, card_id: str, user_id: UUID):
    result = await session.execute(
        text(
            """UPDATE card_blocklist SET resolved_by_user_id = :user_id, resolved_at = NOW()
               WHERE card_id = :card_id AND resolved_at IS NULL
               RETURNING id, card_id, report_reason, reported_at, resolved_at"""
        ),
        {"card_id": card_id, "user_id": user_id},
    )
    return [dict(row) for row in result.mappings()]
