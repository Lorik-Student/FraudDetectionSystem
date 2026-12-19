from collections.abc import Mapping
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import db_session
from ..schemas.users_schema import AccessToken, UserCreate, UserPublic, UserUpdate
from ..security import get_current_user
from ..services.auth import (
    DuplicateUserError,
    authenticate_user,
    delete_user,
    register_user,
    update_user_profile,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
async def register(
    user: UserCreate, session: Annotated[AsyncSession, Depends(db_session)]
) -> UserPublic:
    try:
        return await register_user(
            session, user.username, str(user.email), user.password
        )
    except DuplicateUserError:
        raise HTTPException(status_code=409, detail="Username or email is already registered") from None


@router.post("/token", response_model=AccessToken)
async def issue_token(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> AccessToken:
    token = await authenticate_user(session, form.username, form.password)
    if token is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return AccessToken(access_token=token)


@router.get("/me", response_model=UserPublic)
async def read_current_user(
    user: Annotated[Mapping, Depends(get_current_user)],
) -> UserPublic:
    return user


@router.patch("/me", response_model=UserPublic)
async def update_current_user(
    update: UserUpdate,
    user: Annotated[Mapping, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> UserPublic:
    try:
        return await update_user_profile(session, user["uuid"], str(update.email))
    except DuplicateUserError:
        raise HTTPException(status_code=409, detail="Email is already registered") from None


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_user(
    user: Annotated[Mapping, Depends(get_current_user)],
    session: Annotated[AsyncSession, Depends(db_session)],
) -> Response:
    await delete_user(session, user["uuid"])
    return Response(status_code=status.HTTP_204_NO_CONTENT)
