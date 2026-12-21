import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.services import chat_service

@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    test_engine = create_engine(
        f"sqlite:///{database_path.as_posix()}",
        connect_args={"check_same_thread": False}
    )

    TestingSession = sessionmaker(bind=test_engine)

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        lambda message, history=None: "Mock chatbot response"
    )

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_chat_is_saved(client):
    response = client.post(
        "/chat",
        json={"session_id": "test001", "message": "Hello"}
    )
    assert response.status_code == 200

    history = client.get("/history/test001").json()
    assert len(history) == 1
    assert history[0]["message"] == "Hello"


def test_session_isolation(client):
    client.post(
        "/chat",
        json={"session_id": "user001", "message": "My name is Ahmed"}
    )
    response = client.get("/history/user002")
    assert response.json() == []


def test_empty_message(client):
    response = client.post(
        "/chat",
        json={"session_id": "test001", "message": ""}
    )
    assert response.status_code == 422


def test_delete_history(client):
    client.post(
        "/chat",
        json={"session_id": "delete_test", "message": "Hello"}
    )
    response = client.delete("/history/delete_test")
    assert response.status_code == 200

    history = client.get("/history/delete_test")
    assert history.json() == []


def test_invalid_rating(client):
    response = client.patch(
        "/conversations/1/rating",
        json={"rating": 10}
    )
    assert response.status_code == 422


def test_invalid_file(client):
    response = client.post(
        "/upload",
        files={"file": ("sample.pdf", b"sample content", "application/pdf")}
    )
    assert response.status_code == 400


def test_memory_context(client, monkeypatch):
    received_history = []

    def fake_response(message, history=None):
        received_history.extend(history or [])
        return "Mock response"

    monkeypatch.setattr(chat_service, "generate_response", fake_response)

    client.post(
        "/chat",
        json={"session_id": "memory001", "message": "My name is Ahmed"}
    )
    client.post(
        "/chat",
        json={"session_id": "memory001", "message": "What is my name?"}
    )

    assert {"role": "user", "content": "My name is Ahmed"} in received_history
def test_job_not_found(client):
    response = client.get("/jobs/nonexistent-job")
    assert response.status_code == 404
    assert response.json() == {"detail": "Job not found"}
