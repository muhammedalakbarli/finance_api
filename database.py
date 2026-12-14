"""SQLite access: connection, table creation and query helpers.

All SQL in the project is in this file. Values are always passed separately
through ? placeholders and are never put into the SQL text.
"""

from collections.abc import AsyncIterator
from pathlib import Path

import aiosqlite

from schemas import RecordCreate

DATABASE_PATH = Path(__file__).parent / "finance.db"

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS records (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    title    TEXT NOT NULL,
    amount   REAL NOT NULL CHECK (amount > 0),
    type     TEXT NOT NULL CHECK (type IN ('income', 'expense')),
    date     TEXT NOT NULL,
    category TEXT NOT NULL
)
"""


async def create_table() -> None:
    """Create the records table if it does not exist yet."""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(CREATE_TABLE)
        await db.commit()


async def get_db() -> AsyncIterator[aiosqlite.Connection]:
    """Open a connection for one request and close it afterwards.

    SQLite lets one client write at a time; the others wait up to 30 seconds.
    """
    async with aiosqlite.connect(DATABASE_PATH, timeout=30) as db:
        db.row_factory = aiosqlite.Row
        yield db


async def insert_record(db: aiosqlite.Connection, record: RecordCreate) -> int:
    """Save a record and return the id the database gave it."""
    cursor = await db.execute(
        "INSERT INTO records (title, amount, type, date, category) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            record.title,
            record.amount,
            record.type,
            record.date.isoformat(),
            record.category,
        ),
    )
    await db.commit()
    return cursor.lastrowid


async def fetch_all_records(db: aiosqlite.Connection) -> list[dict]:
    """Return every record, oldest first."""
    cursor = await db.execute("SELECT * FROM records ORDER BY id")
    rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def fetch_record(db: aiosqlite.Connection, record_id: int) -> dict | None:
    """Return one record, or None if the id does not exist."""
    cursor = await db.execute("SELECT * FROM records WHERE id = ?", (record_id,))
    row = await cursor.fetchone()
    return dict(row) if row else None


async def delete_record(db: aiosqlite.Connection, record_id: int) -> bool:
    """Delete one record. Return False if the id does not exist."""
    cursor = await db.execute("DELETE FROM records WHERE id = ?", (record_id,))
    await db.commit()
    return cursor.rowcount > 0
