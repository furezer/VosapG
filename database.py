from __future__ import annotations

from pathlib import Path

import aiosqlite


class SupportRepository:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._connection: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = await aiosqlite.connect(self._db_path)
        self._connection.row_factory = aiosqlite.Row
        await self._connection.execute("PRAGMA foreign_keys = ON;")
        await self._connection.execute("PRAGMA journal_mode = WAL;")
        await self._connection.execute("PRAGMA synchronous = NORMAL;")

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
            self._connection = None

    @property
    def connection(self) -> aiosqlite.Connection:
        if self._connection is None:
            raise RuntimeError("Database is not connected")
        return self._connection

    async def init_schema(self) -> None:
        await self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS blocked_users (
                user_id INTEGER PRIMARY KEY,
                blocked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reason TEXT
            );

            CREATE TABLE IF NOT EXISTS admin_message_links (
                admin_message_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_admin_message_links_user_id
            ON admin_message_links (user_id);
            """
        )
        await self.connection.commit()

    async def is_blocked(self, user_id: int) -> bool:
        async with self.connection.execute(
            "SELECT 1 FROM blocked_users WHERE user_id = ? LIMIT 1",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()
        return row is not None

    async def block_user(self, user_id: int, reason: str | None = None) -> None:
        await self.connection.execute(
            """
            INSERT INTO blocked_users (user_id, reason)
            VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                blocked_at = CURRENT_TIMESTAMP,
                reason = excluded.reason
            """,
            (user_id, reason),
        )
        await self.connection.commit()

    async def unblock_user(self, user_id: int) -> None:
        await self.connection.execute(
            "DELETE FROM blocked_users WHERE user_id = ?",
            (user_id,),
        )
        await self.connection.commit()

    async def save_message_link(self, admin_message_id: int, user_id: int) -> None:
        await self.connection.execute(
            """
            INSERT INTO admin_message_links (admin_message_id, user_id)
            VALUES (?, ?)
            ON CONFLICT(admin_message_id) DO UPDATE SET
                user_id = excluded.user_id
            """,
            (admin_message_id, user_id),
        )
        await self.connection.commit()

    async def get_user_id_by_admin_message(self, admin_message_id: int) -> int | None:
        async with self.connection.execute(
            """
            SELECT user_id
            FROM admin_message_links
            WHERE admin_message_id = ?
            LIMIT 1
            """,
            (admin_message_id,),
        ) as cursor:
            row = await cursor.fetchone()
        return None if row is None else int(row["user_id"])
