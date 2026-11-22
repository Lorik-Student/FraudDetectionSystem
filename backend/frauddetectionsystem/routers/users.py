from ..api import app
from ..database import db_session
from ..models.users import User

from uuid import UUID
from sqlalchemy import select
from fastapi import HTTPException

@app.get("/users/{user_id}")
async def get_user(user_id: UUID):
    async with db_session() as session:
        result = await session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

        if user is None: 
            raise HTTPException(status_code=404, detail="User not found")
        
        return user

@app.post("/users", status_code=202)
async def create_user(user: User):
    async with db_session() as session:
        session.add(user)