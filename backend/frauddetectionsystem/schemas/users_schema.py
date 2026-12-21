from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class UserPublic(BaseModel):
    uuid: UUID
    username: str
    email: EmailStr
    role: str = "analyst"


class UserUpdate(BaseModel):
    email: EmailStr


class AccessToken(BaseModel):
    access_token: str
    token_type: str = "bearer"
