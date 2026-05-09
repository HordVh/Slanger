import aiosqlite
import os

DB_PATH = os.environ.get("CACHE_DB_PATH", "data/cache.db")
CACHE_TTL_HOURS = 48


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS rewrite_cache (
                key       TEXT PRIMARY KEY,
                value     TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Clean up entries older than TTL on startup
        await db.execute(
            "DELETE FROM rewrite_cache WHERE created_at < datetime('now', ?)",
            (f"-{CACHE_TTL_HOURS} hours",),
        )
        await db.commit()


async def get_cached(key: str) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT value FROM rewrite_cache WHERE key = ? AND created_at > datetime('now', ?)",
            (key, f"-{CACHE_TTL_HOURS} hours"),
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else None


async def set_cached(key: str, value: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO rewrite_cache (key, value) VALUES (?, ?)",
            (key, value),
        )
        await db.commit()
