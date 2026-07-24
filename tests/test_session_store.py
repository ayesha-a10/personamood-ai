import os
import tempfile
import unittest
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from session_store import SessionStore


class SessionStoreTest(unittest.TestCase):
    def test_save_and_load_session(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "sessions.db")
            store = SessionStore(db_path)

            store.save_session(
                session_id="user-1",
                conversation=[
                    {"role": "user", "content": "hello"},
                    {"role": "assistant", "content": "hi"},
                ],
                personality={"O": 0.8, "C": 0.6, "E": 0.5, "A": 0.7, "N": 0.4},
            )

            session = store.load_session("user-1")

            self.assertEqual(session["conversation"][0]["content"], "hello")
            self.assertEqual(session["personality"]["O"], 0.8)

    def test_save_and_load_mood_state(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "sessions.db")
            store = SessionStore(db_path)

            store.save_session(
                session_id="user-2",
                conversation=[{"role": "user", "content": "hello"}],
                personality={"O": 0.8},
                mood="sadness",
            )

            session = store.load_session("user-2")

            self.assertEqual(session["mood"], "sadness")

    def test_clear_session_removes_stored_state(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "sessions.db")
            store = SessionStore(db_path)

            store.save_session(
                session_id="user-1",
                conversation=[{"role": "user", "content": "hello"}],
                personality={"O": 0.8},
            )

            store.clear_session("user-1")

            self.assertIsNone(store.load_session("user-1"))


if __name__ == "__main__":
    unittest.main()
