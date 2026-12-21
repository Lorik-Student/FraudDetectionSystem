from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def get_thresholds(session: AsyncSession):
    result = await session.execute(
        text(
            """SELECT review_threshold, block_threshold, updated_at
               FROM risk_thresholds WHERE id = 1"""
        )
    )
    row = result.mappings().one()
    return dict(row)


async def update_thresholds(
    session: AsyncSession,
    review_threshold: float,
    block_threshold: float,
    updated_by: UUID,
):
    result = await session.execute(
        text(
            """UPDATE risk_thresholds SET review_threshold = :review_threshold,
                   block_threshold = :block_threshold, updated_by_user_id = :updated_by,
                   updated_at = NOW()
               WHERE id = 1
               RETURNING review_threshold, block_threshold, updated_at"""
        ),
        {
            "review_threshold": review_threshold,
            "block_threshold": block_threshold,
            "updated_by": updated_by,
        },
    )
    return dict(result.mappings().one())
