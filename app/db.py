import aiosqlite
from datetime import datetime
from app.config import DB_NAME


async def create_table():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_state (
                user_id INTEGER PRIMARY KEY,
                question_index INTEGER DEFAULT 0,
                correct_count INTEGER DEFAULT 0,
                total_answered INTEGER DEFAULT 0
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                correct INTEGER,
                total INTEGER,
                updated_at TEXT
            )
            """
        )
        await db.commit()


# --- Состояние квиза ---
async def get_quiz_index(user_id: int) -> int:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            "SELECT question_index FROM quiz_state WHERE user_id=?",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()
            return row[0] if row else 0


async def update_quiz_index(user_id: int, index: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO quiz_state(user_id, question_index) VALUES (?, ?)\n"
            "ON CONFLICT(user_id) DO UPDATE SET question_index=excluded.question_index",
            (user_id, index),
        )
        await db.commit()


async def reset_state(user_id: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO quiz_state(user_id, question_index, correct_count, total_answered) VALUES (?, 0, 0, 0)\n"
            "ON CONFLICT(user_id) DO UPDATE SET question_index=0, correct_count=0, total_answered=0",
            (user_id,),
        )
        await db.commit()


async def add_answer(user_id: int, is_right: bool):
    async with aiosqlite.connect(DB_NAME) as db:
        if is_right:
            await db.execute(
                "UPDATE quiz_state SET correct_count = correct_count + 1, total_answered = total_answered + 1 WHERE user_id=?",
                (user_id,),
            )
        else:
            await db.execute(
                "UPDATE quiz_state SET total_answered = total_answered + 1 WHERE user_id=?",
                (user_id,),
            )
        await db.commit()


async def get_counters(user_id: int) -> tuple[int, int]:
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            "SELECT correct_count, total_answered FROM quiz_state WHERE user_id=?",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if not row:
                return 0, 0
            return int(row[0]), int(row[1])


# --- Результаты ---
async def save_result(user_id: int, username: str | None, first_name: str | None, correct: int, total: int):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """
            INSERT INTO results(user_id, username, first_name, correct, total, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username=excluded.username,
                first_name=excluded.first_name,
                correct=excluded.correct,
                total=excluded.total,
                updated_at=excluded.updated_at
            """,
            (user_id, username, first_name, correct, total, datetime.utcnow().isoformat()),
        )
        await db.commit()


async def get_last_results(limit: int = 10):
    async with aiosqlite.connect(DB_NAME) as db:
        async with db.execute(
            "SELECT username, first_name, correct, total, updated_at FROM results ORDER BY updated_at DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = await cursor.fetchall()
            return rows or []
