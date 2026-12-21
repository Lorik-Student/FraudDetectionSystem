"""Promote an existing analyst account to admin for local setup."""

import argparse
import asyncio

from frauddetectionsystem.database import get_sessionmaker
from sqlalchemy import text


async def promote(username: str) -> bool:
    async with get_sessionmaker()() as session, session.begin():
        result = await session.execute(
            text("UPDATE users SET role = 'admin' WHERE username = :username"),
            {"username": username},
        )
        return result.rowcount == 1


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    arguments = parser.parse_args()
    if not await promote(arguments.username):
        raise SystemExit("No matching user was found")
    print(f"Promoted {arguments.username} to admin")


if __name__ == "__main__":
    asyncio.run(main())
