"""Postgres access through a connection pool."""
from psycopg_pool import AsyncConnectionPool

from app.config import DATABASE_URL

# A few connections opened once and reused, instead of one new connection per request.
pool = AsyncConnectionPool(conninfo=DATABASE_URL, min_size=1, max_size=10, open=False)


async def insert_link(code: str, long_url: str) -> None:
    async with pool.connection() as conn:
        await conn.execute(
            "INSERT INTO links (code, long_url) VALUES (%s, %s)", (code, long_url)
        )


async def get_long_url(code: str) -> str | None:
    async with pool.connection() as conn:
        cur = await conn.execute("SELECT long_url FROM links WHERE code = %s", (code,))
        row = await cur.fetchone()
        return row[0] if row else None