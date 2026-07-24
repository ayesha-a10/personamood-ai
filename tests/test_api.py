import os
import tempfile
import unittest
from pathlib import Path
import sys
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
API_DIR = PROJECT_ROOT / "api"

if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))
if str(API_DIR) not in sys.path:
    sys.path.append(str(API_DIR))

from fastapi.testclient import TestClient
import main
from main import app
from session_store import SessionStore


class ApiValidationTest(unittest.TestCase):
    def test_health_reports_readiness(self):
        client = TestClient(app)

        response = client.get("/health")

        payload = response.json()

        self.assertEqual(response.status_code, 200)
        self.assertIn("status", payload)
        self.assertIn("bot_ready", payload)
        self.assertIn("session_store_ready", payload)
        self.assertIn("missing_dependencies", payload)
        self.assertEqual(payload["missing_dependencies"], [])

    def test_chat_returns_response_shape(self):
        client = TestClient(app)

        response = client.post(
            "/chat",
            json={"message": "hello"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("personality", payload)
        self.assertIn("mood", payload)
        self.assertIn("response", payload)

    def test_chat_rejects_empty_message(self):
        client = TestClient(app)

        response = client.post(
            "/chat",
            json={"message": "   "},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("empty", response.json()["detail"].lower())

    def test_clear_removes_persisted_session_state(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = os.path.join(temp_dir, "sessions.db")
            store = SessionStore(db_path)
            store.save_session(
                session_id="session-123",
                conversation=[{"role": "user", "content": "hello"}],
                personality={"O": 0.8},
            )

            class DummyBot:
                def clear_memory(self):
                    return None

            with patch("main.session_store", store):
                with patch.dict(main.bot_sessions, {"session-123": DummyBot()}, clear=False):
                    client = TestClient(app)
                    response = client.post(
                        "/clear",
                        json={"session_id": "session-123"},
                    )

                    self.assertEqual(response.status_code, 200)
                    self.assertIsNone(store.load_session("session-123"))
                    self.assertNotIn("session-123", main.bot_sessions)


if __name__ == "__main__":
    unittest.main()
