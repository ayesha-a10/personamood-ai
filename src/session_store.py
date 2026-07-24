import json
import os
import sqlite3
from typing import Any, Dict, List, Optional


class SessionStore:
    def __init__(self, db_path: str = "sessions.db"):
        self.db_path = db_path
        self._ensure_db()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _ensure_db(self):
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)

        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    conversation TEXT NOT NULL,
                    personality TEXT NOT NULL,
                    mood TEXT NOT NULL DEFAULT 'neutral',
                    updated_at TEXT NOT NULL
                )
                """
            )

            columns = conn.execute(
                "PRAGMA table_info(sessions)"
            ).fetchall()
            column_names = {column[1] for column in columns}

            if "mood" not in column_names:
                conn.execute(
                    "ALTER TABLE sessions ADD COLUMN mood TEXT NOT NULL DEFAULT 'neutral'"
                )

            conn.commit()

    def save_session(
        self,
        session_id: str,
        conversation: List[Dict[str, Any]],
        personality: Dict[str, Any],
        mood: Optional[str] = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (session_id, conversation, personality, mood, updated_at)
                VALUES (?, ?, ?, ?, datetime('now'))
                ON CONFLICT(session_id)
                DO UPDATE SET
                    conversation = excluded.conversation,
                    personality = excluded.personality,
                    mood = excluded.mood,
                    updated_at = datetime('now')
                """,
                (
                    session_id,
                    json.dumps(conversation),
                    json.dumps(personality),
                    mood or "neutral",
                ),
            )
            conn.commit()

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT conversation, personality, mood FROM sessions WHERE session_id = ?",
                (session_id,),
            )
            row = cursor.fetchone()

        if not row:
            return None

        conversation, personality, mood = row

        return {
            "conversation": json.loads(conversation),
            "personality": json.loads(personality),
            "mood": mood,
        }

    def clear_session(self, session_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM sessions WHERE session_id = ?",
                (session_id,),
            )
            conn.commit()