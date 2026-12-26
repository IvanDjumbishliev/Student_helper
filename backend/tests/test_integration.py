import os
import sys
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4

from chromadb import PersistentClient
from chromadb.api.types import EmbeddingFunction
from chromadb.config import Settings
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema, DropSchema


class TestEmbedding(EmbeddingFunction):
    def __init__(self):
        pass

    @staticmethod
    def name():
        return "test-embedding"

    @staticmethod
    def build_from_config(config):
        return TestEmbedding()

    def get_config(self):
        return {}

    def __call__(self, input):
        return [[1.0, 0.0] for _ in input]


class BackendIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if {"app", "extensions"}.intersection(sys.modules):
            raise RuntimeError("Run integration tests in a fresh Python process.")

        url = make_url(os.environ["TEST_DATABASE_URL"])
        if url.drivername != "postgresql+psycopg":
            raise ValueError("TEST_DATABASE_URL must use postgresql+psycopg")

        # Each run gets its own tables and vector index.
        schema = f"student_helper_test_{uuid4().hex}"
        engine = create_engine(url)
        cls.addClassCleanup(engine.dispose)
        with engine.begin() as connection:
            connection.execute(CreateSchema(schema))

        def drop_schema():
            with engine.begin() as connection:
                connection.execute(DropSchema(schema, cascade=True))

        cls.addClassCleanup(drop_schema)

        test_url = url.set(drivername="postgresql").update_query_dict(
            {"options": f"-csearch_path={schema}"}
        )
        chroma_dir = TemporaryDirectory()
        cls.addClassCleanup(chroma_dir.cleanup)
        vector_store = PersistentClient(
            path=chroma_dir.name,
            settings=Settings(anonymized_telemetry=False),
        )
        chunks = [SimpleNamespace(text="Start "), SimpleNamespace(text="with the definition.")]
        fake_chat = SimpleNamespace(send_message_stream=lambda *, message: iter(chunks))
        cls.create_gemini_chat = Mock(return_value=fake_chat)
        fake_gemini = SimpleNamespace(
            chats=SimpleNamespace(create=cls.create_gemini_chat),
            models=SimpleNamespace(
                generate_content=Mock(return_value=SimpleNamespace(text="Review your notes."))
            ),
        )

        with (
            patch.dict(os.environ, {
                "DATABASE_URL": test_url.render_as_string(hide_password=False),
                "JWT_SECRET_KEY": "student-helper-integration-test-key",
                "GEMINI_API_KEY": "",
                "PYTHON_DOTENV_DISABLED": "1",
            }),
            patch("chromadb.PersistentClient", return_value=vector_store),
            patch(
                "chromadb.utils.embedding_functions.SentenceTransformerEmbeddingFunction",
                return_value=TestEmbedding(),
            ),
            patch("google.genai.Client", return_value=fake_gemini),
        ):
            from app import app, socketio
            from extensions import chat_collection, collection

        cls.app = app
        cls.socketio = socketio
        cls.events = collection
        cls.chat_history = chat_collection
        app.config["TESTING"] = True

    def setUp(self):
        self.http = self.app.test_client()

    def register_and_login(self):
        email = f"{uuid4().hex}@example.test"
        credentials = {"email": email, "password": "test-password"}
        response = self.http.post("/auth/register", json=credentials)
        self.assertEqual(response.status_code, 201, response.get_json())
        response = self.http.post("/auth/login", json=credentials)
        self.assertEqual(response.status_code, 200, response.get_json())
        token = response.get_json()["access_token"]
        return email, {"Authorization": f"Bearer {token}"}

    def test_authentication(self):
        self.assertEqual(self.http.get("/auth/myInfo").status_code, 401)
        email, headers = self.register_and_login()
        response = self.http.get("/auth/myInfo", headers=headers)
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual(response.get_json()["email"], email)
        self.assertEqual(
            self.http.post("/auth/login", json={"email": email, "password": "wrong"}).status_code,
            401,
        )

    def test_calendar_persists_and_indexes_events_for_the_owner(self):
        _, owner = self.register_and_login()
        _, other = self.register_and_login()
        event = {"date": "2026-09-10", "type": "homework", "description": "Review osmosis"}
        response = self.http.post("/events", headers=owner, json=event)
        self.assertEqual(response.status_code, 201, response.get_json())
        event_id = response.get_json()["data"]["id"]
        indexed = self.events.get(ids=[str(event_id)])
        self.assertEqual(indexed["documents"], ["Date: 2026-09-10, Task: Review osmosis"])

        owner_events = self.http.get("/events", headers=owner).get_json()
        self.assertEqual(owner_events[event["date"]][0]["id"], event_id)
        self.assertEqual(self.http.get("/events", headers=other).get_json(), {})

        deletion = {"id": str(event_id)}
        self.assertEqual(
            self.http.post("/events/delete", headers=other, json=deletion).status_code,
            404,
        )
        self.assertEqual(
            self.http.post("/events/delete", headers=owner, json=deletion).status_code,
            200,
        )
        self.assertEqual(self.http.get("/events", headers=owner).get_json(), {})
        self.assertEqual(self.events.get(ids=[str(event_id)])["ids"], [])

    def test_scores_are_aggregated_for_the_current_user(self):
        _, owner = self.register_and_login()
        _, other = self.register_and_login()
        for headers, score, total in [(owner, 3, 4), (owner, 1, 2), (other, 2, 2)]:
            response = self.http.post(
                "/save-score",
                headers=headers,
                json={"subject": "Biology", "score": score, "total": total},
            )
            self.assertEqual(response.status_code, 201, response.get_json())

        response = self.http.get("/recent-scores", headers=owner)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"total_tests": 2, "avg_percentage": 62.5})

    def test_schoolwork_analysis_is_saved_and_listed_for_the_owner(self):
        _, owner = self.register_and_login()
        _, other = self.register_and_login()
        response = self.http.post(
            "/chat/analyze-schoolwork",
            headers=owner,
            json={"type": "past_exam", "subject": "Biology", "topic": "Osmosis"},
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        analysis_id = response.get_json()["id"]
        response = self.http.get("/schoolwork/recents", headers=owner)
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertEqual([entry["id"] for entry in response.get_json()], [analysis_id])
        self.assertEqual(self.http.get("/schoolwork/recents", headers=other).get_json(), [])

    def test_socket_chat_streams_and_keeps_history_private(self):
        self.assertFalse(self.socketio.test_client(self.app).is_connected())
        _, owner = self.register_and_login()
        token = owner["Authorization"].removeprefix("Bearer ")
        socket = self.socketio.test_client(self.app, auth={"token": token})
        self.assertTrue(socket.is_connected())
        self.addCleanup(socket.disconnect)
        self.assertEqual(socket.get_received()[0]["name"], "chat:connected")

        session_id = uuid4().hex
        message = "How should I study osmosis?"
        socket.emit("chat:send", {"session_id": session_id, "message": message})

        events = socket.get_received()
        self.assertEqual([event["name"] for event in events], [
            "chat:stream:start",
            "chat:stream:chunk",
            "chat:stream:chunk",
            "chat:stream:end",
        ])
        self.assertEqual([event["args"][0]["chunk"] for event in events[1:-1]], [
            "Start ", "with the definition.",
        ])
        self.assertEqual(events[-1]["args"][0]["reply"], "Start with the definition.")

        _, other = self.register_and_login()
        denied_message = {"session_id": session_id, "message": "Continue"}
        response = self.http.post("/chat/message", headers=other, json=denied_message)
        self.assertEqual(response.status_code, 404, response.get_json())

        other_token = other["Authorization"].removeprefix("Bearer ")
        other_socket = self.socketio.test_client(self.app, auth={"token": other_token})
        self.assertTrue(other_socket.is_connected())
        self.addCleanup(other_socket.disconnect)
        other_socket.get_received()
        other_socket.emit("chat:send", denied_message)
        error = other_socket.get_received()[-1]
        self.assertEqual(error["name"], "chat:error")
        self.assertEqual(error["args"], [{"error": "Chat session not found"}])
        self.create_gemini_chat.assert_called_once()

        response = self.http.get("/chat/history", headers=owner)
        self.assertEqual(response.status_code, 200, response.get_json())
        session, = response.get_json()
        self.assertEqual(session["id"], session_id)
        self.assertEqual(
            [(entry["role"], entry["content"]) for entry in session["messages"]],
            [("user", message), ("assistant", "Start with the definition.")],
        )
        indexed = self.chat_history.get(where={"session_id": session_id})
        self.assertCountEqual(indexed["documents"], [message, "Start with the definition."])
