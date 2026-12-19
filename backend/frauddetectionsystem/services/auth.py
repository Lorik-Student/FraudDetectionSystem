from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from ..repositories.users import (
    delete_user as delete_user_record,
)
from ..repositories.users import (
    find_user_by_username,
    insert_user,
    update_user_email,
)
from ..security import create_access_token, hash_password, verify_password


class DuplicateUserError(Exception):
    pass


async def register_user(session: AsyncSession, username: str, email: str, password: str):
    try:
        user = await insert_user(session, username, email, hash_password(password))
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise DuplicateUserError from None
    return user


async def authenticate_user(session: AsyncSession, username: str, password: str):
    user = await find_user_by_username(session, username)
    if user is None or not verify_password(password, user["password_hash"]):
        return None
    return create_access_token(user["uuid"])


async def update_user_profile(session: AsyncSession, user_id: UUID, email: str):
    try:
        user = await update_user_email(session, user_id, email)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise DuplicateUserError from None
    return user


async def delete_user(session: AsyncSession, user_id: UUID) -> None:
    await delete_user_record(session, user_id)
    await session.commit()
