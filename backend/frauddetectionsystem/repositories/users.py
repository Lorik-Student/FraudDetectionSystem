from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

USER_COLUMNS = "uuid, username, email, password_hash, role"


async def find_user_by_username(session: AsyncSession, username: str):
    result = await session.execute(
        text(f"SELECT {USER_COLUMNS} FROM users WHERE username = :username"),
        {"username": username},
    )
    return result.mappings().one_or_none()


async def find_user_by_id(session: AsyncSession, user_id: UUID):
    result = await session.execute(
        text(f"SELECT {USER_COLUMNS} FROM users WHERE uuid = :user_id"),
        {"user_id": user_id},
    )
    return result.mappings().one_or_none()


async def find_existing_user_ids(session: AsyncSession, user_ids: set[UUID]) -> set[UUID]:
    if not user_ids:
        return set()
    result = await session.execute(
        text(
            "SELECT uuid FROM users "
            "WHERE uuid = ANY(CAST(:user_ids AS UUID[])) FOR KEY SHARE"
        ),
        {"user_ids": list(user_ids)},
    )
    return {row["uuid"] for row in result.mappings()}


async def insert_user(
    session: AsyncSession, username: str, email: str, password_hash: str
):
    result = await session.execute(
        text(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (:username, :email, :password_hash)
            RETURNING uuid, username, email
            """
        ),
        {"username": username, "email": email, "password_hash": password_hash},
    )
    return result.mappings().one()


async def update_user_email(session: AsyncSession, user_id: UUID, email: str):
    result = await session.execute(
        text(
            """
            UPDATE users SET email = :email
            WHERE uuid = :user_id
            RETURNING uuid, username, email
            """
        ),
        {"user_id": user_id, "email": email},
    )
    return result.mappings().one_or_none()


async def delete_user(session: AsyncSession, user_id: UUID) -> None:
    await session.execute(
        text("DELETE FROM users WHERE uuid = :user_id"), {"user_id": user_id}
    )
