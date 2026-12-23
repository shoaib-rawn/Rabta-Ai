import json
from datetime import date
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.services import chat_service, crew_tools, rag, tools
from app import index_knowledge
from app.database import Base, get_db
from app.main import app
from app.models import KnowledgeChunk, Order
from app.services import chat_service, rag, tools
from app.services.chatbot import script_instruction
from app.services.rag import chunk_markdown, cosine_similarity, split_long_text
from app.services.tools import get_order_status, run_tool
from app.services import chat_service, crew_service, crew_tools, rag, tools
from app.services.tools import count_working_days, get_order_status, run_tool

# ---------- Fixtures ----------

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
        lambda message, history=None, db=None: "Mock chatbot response"
    )

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


@pytest.fixture
def db_session(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'tools.db').as_posix()}")
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine)
    db = TestingSession()

    db.add(Order(
        id="ORD-1001", customer_name="Ahmed", product="Wireless Keyboard",
        status="delivered", order_date=date(2026, 12, 1), delivered_date=date(2026, 12, 9)
    ))
    db.commit()

    try:
        yield db
    finally:
        db.close()
        engine.dispose()


def add_chunk(db, heading, vector, model=None):
    db.add(KnowledgeChunk(
        business="testshop", source="test.md", heading=heading,
        text=f"Test > {heading}", embedding=json.dumps(vector),
        embedding_model=model or rag.EMBEDDING_MODEL,
    ))
    db.commit()


# ---------- API tests (Day 1-2) ----------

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

    def fake_response(message, history=None, db=None):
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


# ---------- Order tool tests (Day 3) ----------

def test_tool_finds_order(db_session):
    result = get_order_status(db_session, "ord-1001 ")
    assert result["found"] is True
    assert result["status"] == "delivered"
    assert result["days_from_order_to_delivery"] == 8
    assert result["days_since_delivery"] >= 0
    assert "customer_name" not in result
    assert result["working_days_from_order_to_delivery"] == 6
    assert result["damage_report_window_open"] is False
    assert result["return_window_open"] is False
    
def test_tool_unknown_order(db_session):
    result = get_order_status(db_session, "ORD-9999")
    assert result["found"] is False


def test_tool_invalid_id(db_session):
    result = get_order_status(db_session, "hello")
    assert result["found"] is False
    assert "Invalid" in result["error"]


def test_run_tool_valid(db_session):
    result = run_tool("get_order_status", '{"order_id": "ORD-1001"}', db_session)
    assert result["found"] is True


def test_run_tool_unknown(db_session):
    result = run_tool("delete_all_orders", "{}", db_session)
    assert "Unknown tool" in result["error"]


def test_script_detection():
    assert "Urdu script" in script_instruction("میرا آرڈر کہاں ہے؟")
    assert "English letters" in script_instruction("mera order kahan hai?")


# ---------- RAG tests (Day 4) ----------

def test_chunk_markdown_splits_by_heading():
    text = "# Policy\n\n## Refunds\nRefunds take 5 days.\n\n## Warranty\nWarranty is 6 months."
    chunks = chunk_markdown(text, "test.md")
    assert len(chunks) == 2
    assert chunks[0]["heading"] == "Refunds"
    assert chunks[1]["text"] == "Policy > Warranty\nWarranty is 6 months."


def test_split_long_text_overlap():
    text = " ".join(f"w{i}" for i in range(250))
    pieces = split_long_text(text, max_words=100, overlap=20)
    assert len(pieces) == 3
    assert pieces[1].split()[0] == "w80"


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == 1.0
    assert cosine_similarity([1, 0], [0, 1]) == 0.0
    assert round(cosine_similarity([1, 1], [1, 0]), 3) == 0.707
    assert cosine_similarity([0, 0], [1, 0]) == 0.0


def test_index_business_is_idempotent(db_session, monkeypatch):
    monkeypatch.setattr(
        index_knowledge, "embed_texts",
        lambda texts: [[0.1, 0.2, 0.3] for _ in texts]
    )

    first = index_knowledge.index_business(db_session, "pakshop")
    second = index_knowledge.index_business(db_session, "pakshop")

    total = db_session.query(KnowledgeChunk).filter(KnowledgeChunk.business == "pakshop").count()
    assert first > 0
    assert first == second
    assert total == first


def test_search_ranks_and_filters(db_session, monkeypatch):
    add_chunk(db_session, "Warranty", [1.0, 0.0])
    add_chunk(db_session, "Payments", [0.0, 1.0])
    add_chunk(db_session, "Delivery", [0.8, 0.6])
    monkeypatch.setattr(rag, "embed_texts", lambda texts: [[1.0, 0.0]])

    results = rag.search_knowledge(db_session, "testshop", "warranty?", top_k=3, min_score=0.5)

    assert [r["heading"] for r in results] == ["Warranty", "Delivery"]
    assert results[0]["score"] == 1.0


def test_search_detects_model_mismatch(db_session):
    add_chunk(db_session, "Old", [1.0, 0.0], model="some-old-model")
    with pytest.raises(RuntimeError):
        rag.search_knowledge(db_session, "testshop", "anything")


# ---------- search_policies tool tests (Day 4) ----------

def test_search_policies_found(db_session, monkeypatch):
    monkeypatch.setattr(tools, "search_knowledge", lambda db, business, query: [
        {"source": "warranty.md", "heading": "Electronics warranty",
         "text": "6-month warranty", "score": 0.8}
    ])
    result = tools.search_policies(db_session, "warranty period")
    assert result["found"] is True
    assert result["results"][0]["source"] == "warranty.md"


def test_search_policies_not_found(db_session, monkeypatch):
    monkeypatch.setattr(tools, "search_knowledge", lambda db, business, query: [])
    result = tools.search_policies(db_session, "pizza recipe")
    assert result["found"] is False


def test_search_policies_rejects_empty_query(db_session):
    result = tools.search_policies(db_session, "   ")
    assert result["found"] is False
    assert "error" in result
EVAL_DIR = Path(__file__).resolve().parent.parent / "eval"


def test_eval_case_files_are_valid():
    chat_cases = json.loads((EVAL_DIR / "chat_cases.json").read_text(encoding="utf-8"))
    for case in chat_cases:
        assert {"id", "message", "required_tools", "reply_language", "expected"} <= case.keys()

    ids = [case["id"] for case in chat_cases]
    assert len(ids) == len(set(ids))

    retrieval_cases = json.loads((EVAL_DIR / "retrieval_cases.json").read_text(encoding="utf-8"))
    for case in retrieval_cases:
        assert {"query", "language", "expected_source", "expected_heading"} <= case.keys()
def test_crew_order_tool_reuses_safe_tool(db_session, monkeypatch):
    monkeypatch.setattr(crew_tools, "SessionLocal", lambda: db_session)
    result = json.loads(crew_tools.OrderStatusTool().run(order_id="ord-1001"))
    assert result["found"] is True
    assert result["order_id"] == "ORD-1001"
    assert "customer_name" not in result
def test_count_working_days():
    assert count_working_days(date(2026, 12, 1), date(2026, 12, 9)) == 6
    assert count_working_days(date(2026, 12, 4), date(2026, 12, 7)) == 1


def test_detect_reply_language():
    assert crew_service.detect_reply_language("The order arrived late.") == "English"
    assert crew_service.detect_reply_language("mera order late aya hai").startswith("Roman Urdu")
    assert crew_service.detect_reply_language("میرا آرڈر دیر سے آیا") == "Urdu script"


def test_complaint_crew_least_privilege():
    crew = crew_service.build_complaint_crew()
    analyst, checker, writer = crew.agents
    assert len(crew.tasks) == 3
    assert analyst.tools == []
    assert writer.tools == []
    assert {tool.name for tool in checker.tools} == {"get_order_status", "search_policies"}
