import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

os.environ["ENABLE_LEGACY_DEMOS"] = "true"
os.environ["DATABASE_URL"] = "sqlite://"

from app import index_knowledge
from app.database import Base, get_db
from app.main import app
from app.models import Job, KnowledgeChunk, Order, OrderQuote, Product, StoreOrder, StoreOrderItem
from app.routers import complaints
from app.services import chat_service, crew_service, crew_tools, rag, tools
from app.services.catalog import CatalogError, import_catalog, parse_catalog_csv
from app.services.chatbot import script_instruction
from app.services.guardrails import review_draft
from app.services.orders import (
    OrderError, can_transition, create_quote, is_confirmation, place_order,
)
from app.services.product_search import parse_size, search_catalog
from app.services.rag import chunk_markdown, cosine_similarity, split_long_text
from app.services.tools import business_tools, count_working_days, get_order_status, run_tool
from scripts.eval_complaints import finding_ok

EVAL_DIR = Path(__file__).resolve().parent.parent / "eval"
CSV_HEADER = "product_id,name,category,size_value,size_unit,price,in_stock,aliases\n"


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

    monkeypatch.setenv("WARMUP_EMBEDDINGS", "false")
    app.dependency_overrides[get_db] = override_get_db

    monkeypatch.setattr(
        chat_service,
        "generate_response",
        lambda message, history=None, db=None, **kwargs: "Mock chatbot response"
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


def load_store_catalog(db_session):
    rows = parse_catalog_csv(CSV_HEADER + (
        "TARAMIRA-OIL-250-ML,Taramira Oil,Cold Pressed Oils,250,ML,400,yes,taramira\n"
        "DESI-GHEE-500-G,Desi Ghee,Kitchen Essentials,500,G,1700,yes,desi ghee\n"
        "HERBAL-SHAMPOO,Herbal Shampoo,Herbal Blends,,,,no,shampoo\n"
    ))
    import_catalog(db_session, "naturesfresh", rows)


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

    def fake_response(message, history=None, db=None, **kwargs):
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


def test_chat_returns_conversation_id(client):
    data = client.post("/chat", json={"session_id": "id_test", "message": "Hello"}).json()
    history = client.get("/history/id_test").json()
    assert data["conversation_id"] == history[0]["id"]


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


def test_tool_returns_result_for_undelivered_order(db_session):
    db_session.add(Order(
        id="ORD-2002", customer_name="Sara", product="Bluetooth Headphones",
        status="shipped", order_date=date(2026, 12, 15), delivered_date=None
    ))
    db_session.commit()

    result = get_order_status(db_session, "ORD-2002")

    assert result is not None
    assert result["status"] == "shipped"
    assert "days_since_delivery" not in result


def test_run_tool_valid(db_session, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "pakshop")
    result = run_tool("get_order_status", '{"order_id": "ORD-1001"}', db_session)
    assert result["found"] is True


def test_run_tool_unknown(db_session):
    result = run_tool("delete_all_orders", "{}", db_session)
    assert "Unknown tool" in result["error"]


def test_count_working_days():
    assert count_working_days(date(2026, 12, 1), date(2026, 12, 9)) == 6
    assert count_working_days(date(2026, 12, 4), date(2026, 12, 7)) == 1


# ---------- Language tests (Day 3, 6, 7, 8) ----------

def test_script_detection():
    assert "Urdu script" in script_instruction("میرا آرڈر کہاں ہے؟")
    assert "English letters" in script_instruction("mera order kahan hai?")


def test_short_message_inherits_conversation_language():
    history = [
        {"role": "user", "content": "warranty kitni hai?"},
        {"role": "assistant", "content": "6 maheene."},
    ]
    assert "Roman Urdu" in script_instruction("5000?", history)
    assert "Reply in English" in script_instruction("5000?")


def test_store_words_detect_roman_urdu():
    assert "Roman Urdu" in script_instruction("desi ghee aadha kilo?")
    assert "Roman Urdu" in script_instruction("shehad chhoti makhi wala")
    assert "Roman Urdu" in script_instruction("coconut oil chiye")
    assert "Roman Urdu" in script_instruction("NF-KLU88R raste main he?")
    assert "Reply in English" in script_instruction("How much is desi ghee 1 kg?")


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


# ---------- Eval file tests ----------

def test_eval_case_files_are_valid():
    chat_cases = json.loads((EVAL_DIR / "chat_cases.json").read_text(encoding="utf-8"))
    for case in chat_cases:
        assert {"id", "message", "required_tools", "reply_language", "expected"} <= case.keys()

    ids = [case["id"] for case in chat_cases]
    assert len(ids) == len(set(ids))

    retrieval_cases = json.loads((EVAL_DIR / "retrieval_cases.json").read_text(encoding="utf-8"))
    for case in retrieval_cases:
        assert {"query", "language", "expected_source", "expected_heading"} <= case.keys()

    complaint_cases = json.loads((EVAL_DIR / "complaint_cases.json").read_text(encoding="utf-8"))
    for case in complaint_cases:
        assert {"id", "complaint_text", "expected_order_id", "findings",
                "reply_language", "draft_must_not_contain", "draft_must_contain_any"} <= case.keys()


def test_store_eval_cases_are_valid():
    cases = json.loads((EVAL_DIR / "store_cases.json").read_text(encoding="utf-8"))
    required = {"id", "required_tools", "reply_language", "must_contain_any", "must_not_contain", "expected"}
    languages = {"english", "roman_urdu", "urdu_script"}

    for case in cases:
        assert required <= case.keys(), case.get("id")
        assert ("message" in case) != ("turns" in case), case["id"]
        if "turns" in case:
            assert len(case["turns"]) >= 2, case["id"]
        assert case["reply_language"] in languages, case["id"]
        assert not set(case.get("forbidden_tools", [])) & set(case["required_tools"]), case["id"]

    ids = [case["id"] for case in cases]
    assert len(ids) == len(set(ids))


# ---------- Complaint crew tests (Day 5) ----------

def test_crew_order_tool_reuses_safe_tool(db_session, monkeypatch):
    monkeypatch.setattr(crew_tools, "SessionLocal", lambda: db_session)
    result = json.loads(crew_tools.OrderStatusTool().run(order_id="ord-1001"))
    assert result["found"] is True
    assert result["order_id"] == "ORD-1001"
    assert "customer_name" not in result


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


def test_submit_complaint_creates_job(client, monkeypatch):
    received = {}
    monkeypatch.setattr(
        complaints, "process_complaint_job",
        lambda job_id, text: received.update(job_id=job_id, text=text)
    )

    response = client.post("/complaints", json={"complaint_text": "My order ORD-1001 arrived late."})
    assert response.status_code == 202

    job_id = response.json()["job_id"]
    assert received["job_id"] == job_id

    job = client.get(f"/jobs/{job_id}").json()
    assert job["status"] == "pending"


def test_complaint_too_short(client):
    response = client.post("/complaints", json={"complaint_text": "bad"})
    assert response.status_code == 422


def test_review_draft_flags_risky_promises():
    flags = review_draft("We will refund you shortly. Email support@pakshop.com. Kripya wait karein.")
    assert "promises compensation" in flags
    assert "mentions an unstated timeline" in flags
    assert "contains contact details" in flags
    assert "contains a Hindi word in an Urdu reply" in flags


def test_review_draft_allows_clean_reply():
    assert review_draft("We are sorry for the delay. Our support team will review your case.") == []


def test_approval_flow(client, monkeypatch):
    monkeypatch.setattr(complaints, "process_complaint_job", lambda job_id, text: None)
    job_id = client.post(
        "/complaints", json={"complaint_text": "My order ORD-1001 arrived late."}
    ).json()["job_id"]

    early = client.post(f"/complaints/{job_id}/approve", json={"reviewer_name": "Shoaib"})
    assert early.status_code == 409

    db = next(app.dependency_overrides[get_db]())
    job = db.get(Job, job_id)
    job.status = "awaiting_approval"
    job.result = json.dumps({"draft_reply": "Sorry for the delay.", "review_flags": []})
    db.commit()
    db.close()

    approved = client.post(
        f"/complaints/{job_id}/approve",
        json={"reviewer_name": "Shoaib", "edited_reply": "We are sorry for the delay."},
    )
    assert approved.status_code == 200
    assert approved.json()["final_reply"] == "We are sorry for the delay."

    again = client.post(f"/complaints/{job_id}/approve", json={"reviewer_name": "Shoaib"})
    assert again.status_code == 409


def test_finding_ok_matches_label_on_same_line():
    text = (
        "FINDINGS:\n"
        "- Late delivery: POLICY BROKEN BY PAKSHOP - 6 working days\n"
        "- Damaged packaging: UNCLEAR - window closed"
    )
    assert finding_ok(text, ["deliver"], "POLICY BROKEN BY PAKSHOP")
    assert finding_ok(text, ["damag"], "UNCLEAR")
    assert not finding_ok(text, ["damag"], "POLICY BROKEN BY PAKSHOP")


# ---------- Business and catalog tests (Day 7) ----------

def test_business_info_has_only_public_fields(client, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    data = client.get("/business").json()
    assert data["display_name"] == "Nature's Fresh Organic Store"
    assert set(data) == {
        "id", "display_name", "tagline", "city", "address",
        "whatsapp", "website", "currency", "price_note", "is_demo",
    }


def test_parse_catalog_valid_row():
    rows = parse_catalog_csv(
        CSV_HEADER + "TARAMIRA-OIL-250-ML,Taramira Oil,Cold Pressed Oils,250,ML,400,yes,taramira\n"
    )
    assert rows[0]["id"] == "TARAMIRA-OIL-250-ML"
    assert rows[0]["price"] == 400
    assert rows[0]["in_stock"] is True


def test_parse_catalog_rejects_bad_rows():
    text = CSV_HEADER + (
        "TARAMIRA-OIL-250-ML,Taramira Oil,Cold Pressed Oils,250,ML,,yes,\n"
        "TARAMIRA-OIL-250-ML,Taramira Oil,Cold Pressed Oils,250,ML,400,yes,\n"
    )
    with pytest.raises(CatalogError) as error:
        parse_catalog_csv(text)
    assert "Line 2" in str(error.value)
    assert "duplicate" in str(error.value)


def test_import_catalog_is_idempotent(db_session):
    rows = parse_catalog_csv(CSV_HEADER + "ZEERA-250-G,Zeera,Spices,250,G,420,yes,jeera\n")
    assert import_catalog(db_session, "naturesfresh", rows) == 1
    assert import_catalog(db_session, "naturesfresh", rows) == 1
    assert db_session.query(Product).filter(Product.business == "naturesfresh").count() == 1


def test_admin_requires_token(client, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-token")
    assert client.get("/admin/check").status_code == 401
    assert client.get("/admin/check", headers={"X-Admin-Token": "wrong"}).status_code == 401
    assert client.get("/admin/check", headers={"X-Admin-Token": "test-token"}).status_code == 200


def test_admin_catalog_upload(client, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-token")
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    headers = {"X-Admin-Token": "test-token"}

    good = CSV_HEADER + "ZEERA-250-G,Zeera,Spices,250,G,420,yes,jeera\n"
    response = client.post(
        "/admin/catalog", headers=headers,
        files={"file": ("rates.csv", good.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["imported"] == 1

    bad = CSV_HEADER + "ZEERA-250-G,Zeera,Spices,250,G,,yes,jeera\n"
    response = client.post(
        "/admin/catalog", headers=headers,
        files={"file": ("rates.csv", bad.encode("utf-8"), "text/csv")},
    )
    assert response.status_code == 422
    assert "Line 2" in response.json()["detail"]["errors"][0]


def test_catalog_upload_previews_and_guards_removals(client, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-token")
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    headers = {"X-Admin-Token": "test-token"}

    def upload(csv_text, **params):
        return client.post(
            "/admin/catalog", headers=headers, params=params,
            files={"file": ("rates.csv", csv_text.encode("utf-8"), "text/csv")},
        )

    full = CSV_HEADER + (
        "ZEERA-250-G,Zeera,Spices,250,G,420,yes,jeera\n"
        "HALDI-250-G,Haldi,Spices,250,G,320,yes,haldi\n"
    )
    assert upload(full).status_code == 200

    partial = CSV_HEADER + "ZEERA-250-G,Zeera,Spices,250,G,450,yes,jeera\n"

    preview = upload(partial, dry_run="true").json()
    assert preview["applied"] is False
    assert preview["summary"]["removed"] == 1
    assert preview["price_changes"] == [{"product_id": "ZEERA-250-G", "old": 420, "new": 450}]
    assert len(client.get("/products").json()["products"]) == 2

    assert upload(partial).status_code == 409

    assert upload(partial, confirm_removals="true").status_code == 200
    assert len(client.get("/products").json()["products"]) == 1


def test_products_search_uses_aliases(client, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "test-token")
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    csv_text = CSV_HEADER + (
        "ZEERA-250-G,Zeera,Spices,250,G,420,yes,jeera;cumin\n"
        "MUSTARD-OIL-1-L,Mustard Oil,Cold Pressed Oils,1,L,800,yes,sarson ka tel;sarson\n"
    )
    client.post(
        "/admin/catalog", headers={"X-Admin-Token": "test-token"},
        files={"file": ("rates.csv", csv_text.encode("utf-8"), "text/csv")},
    )

    data = client.get("/products", params={"q": "jeera"}).json()
    assert [p["product_id"] for p in data["products"]] == ["ZEERA-250-G"]
    assert data["products"][0]["size"] == "250 G"

    data = client.get("/products", params={"q": "sarson"}).json()
    assert data["products"][0]["price"] == 800
    assert sorted(data["categories"]) == ["Cold Pressed Oils", "Spices"]

    assert client.get("/products", params={"q": "%"}).json()["products"] == []


def test_parse_size_understands_urdu_and_units():
    assert parse_size("taramira oil 250 ml")[:2] == (250.0, "ML")
    assert parse_size("sarson ka tel 1 litre")[:2] == (1000.0, "ML")
    assert parse_size("aadha kilo desi ghee")[:2] == (500.0, "G")
    assert parse_size("shehad")[:2] == (None, None)


def test_search_catalog_finds_alias_and_size(db_session):
    rows = parse_catalog_csv(CSV_HEADER + (
        "MUSTARD-OIL-1-L,Mustard Oil,Cold Pressed Oils,1,L,800,yes,sarson ka tel;sarson\n"
        "MUSTARD-OIL-500-ML,Mustard Oil,Cold Pressed Oils,500,ML,400,yes,sarson ka tel;sarson\n"
        "DESI-GHEE-500-G,Desi Ghee,Kitchen Essentials,500,G,1700,yes,desi ghee;ghee\n"
        "DESI-GHEE-1-KG,Desi Ghee,Kitchen Essentials,1,KG,3300,yes,desi ghee;ghee\n"
        "TARAMIRA-OIL-250-ML,Taramira Oil,Cold Pressed Oils,250,ML,400,yes,taramira\n"
    ))
    import_catalog(db_session, "naturesfresh", rows)

    result = search_catalog(db_session, "naturesfresh", "sarson ka tel 1 litre")
    assert [m["product_id"] for m in result["matches"]] == ["MUSTARD-OIL-1-L"]
    assert result["size_matched"] is True

    result = search_catalog(db_session, "naturesfresh", "aadha kilo desi ghee")
    assert result["matches"][0]["product_id"] == "DESI-GHEE-500-G"

    result = search_catalog(db_session, "naturesfresh", "taramira 5 litre")
    assert result["size_matched"] is False
    assert result["matches"][0]["product_id"] == "TARAMIRA-OIL-250-ML"

    assert search_catalog(db_session, "naturesfresh", "pizza")["found"] is False


def test_tools_are_scoped_per_business(db_session, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    names = {tool["name"] for tool in business_tools()}
    assert names == {
        "search_products", "browse_catalog", "search_policies",
        "get_delivery_charge",
        "prepare_order", "place_order", "get_store_order",
    }

    result = run_tool("get_order_status", '{"order_id": "ORD-1001"}', db_session)
    assert "Unknown tool" in result["error"]


def test_browse_catalog_lists_categories_and_products(db_session, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    load_store_catalog(db_session)

    all_categories = run_tool("browse_catalog", json.dumps({"category": ""}), db_session)
    assert {"category": "Cold Pressed Oils", "products": 1} in all_categories["categories"]

    herbal = run_tool("browse_catalog", json.dumps({"category": "herbal"}), db_session)
    assert herbal["category"] == "Herbal Blends"
    assert herbal["products"][0]["in_stock"] is False

    unknown = run_tool("browse_catalog", json.dumps({"category": "pizza"}), db_session)
    assert unknown["found"] is False


# ---------- Store order tests (Day 8) ----------

def test_store_order_saves_items_and_quote_is_unique(db_session):
    order = StoreOrder(
        id="NF-TEST01", business="naturesfresh", session_id="s1", quote_id="q1",
        customer_name="Bilal", phone="03001234567", total=400,
    )
    order.items = [StoreOrderItem(
        product_id="TARAMIRA-OIL-250-ML", name="Taramira Oil", size="250 ML",
        unit_price=400, quantity=1, line_total=400,
    )]
    db_session.add(order)
    db_session.commit()

    saved = db_session.get(StoreOrder, "NF-TEST01")
    assert saved.status == "pending"
    assert saved.items[0].line_total == 400

    db_session.add(StoreOrder(
        id="NF-TEST02", business="naturesfresh", session_id="s2", quote_id="q1",
        customer_name="Ali", phone="03111234567", total=400,
    ))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_order_status_transitions():
    assert can_transition("pending", "confirmed")
    assert can_transition("shipped", "delivered")
    assert not can_transition("shipped", "pending")
    assert not can_transition("delivered", "cancelled")


def test_create_quote_calculates_totals_in_code(db_session):
    load_store_catalog(db_session)
    quote = create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "taramira-oil-250-ml", "quantity": 2},
        {"product_id": "DESI-GHEE-500-G", "quantity": 1},
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1},
    ])

    assert quote["total"] == 400 * 3 + 1700
    quantities = {line["product_id"]: line["quantity"] for line in quote["items"]}
    assert quantities == {"TARAMIRA-OIL-250-ML": 3, "DESI-GHEE-500-G": 1}

    saved = db_session.get(OrderQuote, quote["quote_id"])
    assert saved.session_id == "s1"
    assert saved.order_id is None


def test_create_quote_rejects_bad_items(db_session):
    load_store_catalog(db_session)
    with pytest.raises(OrderError) as error:
        create_quote(db_session, "naturesfresh", "s1", [
            {"product_id": "HERBAL-SHAMPOO", "quantity": 1},
            {"product_id": "PIZZA-1-KG", "quantity": 1},
            {"product_id": "DESI-GHEE-500-G", "quantity": 0},
        ])

    problems = " ".join(error.value.problems)
    assert "out of stock" in problems
    assert "not in the current rate list" in problems
    assert "between 1 and 20" in problems
    assert db_session.query(OrderQuote).count() == 0

    with pytest.raises(OrderError):
        create_quote(db_session, "naturesfresh", "s1", [
            {"product_id": "DESI-GHEE-500-G", "quantity": True}
        ])


def test_is_confirmation_understands_yes_and_no():
    assert is_confirmation("haan confirm kar do")
    assert is_confirmation("ji theek hai")
    assert is_confirmation("ہاں جی")
    assert not is_confirmation("ji nahi")
    assert not is_confirmation("ruko pehle total batao")
    assert not is_confirmation("Bilal, 03001234567")


def test_place_order_requires_confirmation(db_session):
    load_store_catalog(db_session)
    quote = create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1}
    ])
    with pytest.raises(OrderError):
        place_order(db_session, "naturesfresh", "s1", quote["quote_id"],
                    "Bilal", "03001234567", "Bilal, 03001234567")
    assert db_session.query(StoreOrder).count() == 0


def test_place_order_is_idempotent_and_private(db_session):
    load_store_catalog(db_session)
    quote = create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 2}
    ])

    first = place_order(db_session, "naturesfresh", "s1", quote["quote_id"],
                        "Bilal", "+92 300 1234567", "haan confirm kar do")
    assert first["order_id"].startswith("NF-") and len(first["order_id"]) == 9
    assert first["total"] == 800
    assert first["phone"] == "0300•••4567"
    assert db_session.get(StoreOrder, first["order_id"]).phone == "03001234567"

    again = place_order(db_session, "naturesfresh", "s1", quote["quote_id"],
                        "Bilal", "03001234567", "shukriya")
    assert again["order_id"] == first["order_id"]
    assert again["already_placed"] is True
    assert db_session.query(StoreOrder).count() == 1

    with pytest.raises(OrderError):
        place_order(db_session, "naturesfresh", "s2", quote["quote_id"],
                    "Ali", "03111234567", "haan")


def test_place_order_checks_phone_and_expiry(db_session):
    load_store_catalog(db_session)
    quote = create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "DESI-GHEE-500-G", "quantity": 1}
    ])
    with pytest.raises(OrderError):
        place_order(db_session, "naturesfresh", "s1", quote["quote_id"], "Bilal", "12345", "haan")

    saved = db_session.get(OrderQuote, quote["quote_id"])
    saved.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()
    with pytest.raises(OrderError) as error:
        place_order(db_session, "naturesfresh", "s1", quote["quote_id"],
                    "Bilal", "03001234567", "haan")
    assert "expired" in str(error.value)


def test_place_order_uses_latest_quote_of_the_chat(db_session):
    load_store_catalog(db_session)
    create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1}
    ])
    create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "DESI-GHEE-500-G", "quantity": 1}
    ])

    order = place_order(db_session, "naturesfresh", "s1", None,
                        "rawn", "03467201683", "rawn 03467201683 haan")
    assert order["total"] == 1700
    assert order["items"][0]["name"] == "Desi Ghee"


def test_placed_quote_is_not_reused_for_a_new_request(db_session):
    load_store_catalog(db_session)
    create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1}
    ])
    first = place_order(db_session, "naturesfresh", "s1", None,
                        "Shoaib", "03467201683", "haan")

    with pytest.raises(OrderError) as error:
        place_order(db_session, "naturesfresh", "s1", None,
                    "Sara", "03111234567", "haan confirm")

    assert first["order_id"] in str(error.value)
    assert "Nothing new was ordered" in str(error.value)
    assert db_session.query(StoreOrder).count() == 1


def test_place_order_needs_confirmation_after_the_quote(db_session):
    load_store_catalog(db_session)
    turn_started_at = datetime.utcnow()
    create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1}
    ])

    with pytest.raises(OrderError) as error:
        place_order(db_session, "naturesfresh", "s1", None, "Ali", "03211234567",
                    "taramira 250 ml do, Ali 03211234567 haan",
                    confirmed_after=turn_started_at)

    assert "Show this total" in str(error.value)
    assert db_session.query(StoreOrder).count() == 0


def test_order_tools_use_the_server_session(db_session, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    load_store_catalog(db_session)
    context = {"session_id": "s1", "last_user_message": "taramira 2 bottle"}

    quote = run_tool(
        "prepare_order",
        json.dumps({
            "items": [{"product_id": "TARAMIRA-OIL-250-ML", "quantity": 2}],
            "address": "House 1, D-13 Islamabad",
        }),
        db_session, context,
    )
    assert quote["total"] == 800

    order_args = json.dumps({"customer_name": "Bilal", "phone": "03001234567"})
    not_yet = run_tool("place_order", order_args, db_session, context)
    assert "problems" in not_yet

    context["last_user_message"] = "haan confirm"
    order = run_tool("place_order", order_args, db_session, context)
    assert order["order_id"].startswith("NF-")

    status = run_tool(
        "get_store_order", json.dumps({"order_id": order["order_id"]}), db_session
    )
    assert status["status"] == "pending"
    assert "phone" not in status and "customer_name" not in status


def test_order_tools_reject_ai_supplied_session(db_session, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    load_store_catalog(db_session)
    create_quote(db_session, "naturesfresh", "victim", [
        {"product_id": "DESI-GHEE-500-G", "quantity": 1}
    ])
    attacker = {"session_id": "attacker", "last_user_message": "haan"}

    with_session = json.dumps({
        "customer_name": "Attacker", "phone": "03001234567", "session_id": "victim",
    })
    assert "error" in run_tool("place_order", with_session, db_session, attacker)

    plain = json.dumps({"customer_name": "Attacker", "phone": "03001234567"})
    result = run_tool("place_order", plain, db_session, attacker)
    assert "No order has been prepared" in result["problems"][0]

    assert "error" in run_tool("place_order", plain, db_session, None)
    assert db_session.query(StoreOrder).count() == 0


# ---------- Receipt tests (Day 8) ----------

def test_receipt_only_for_the_ordering_chat(client, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    db = next(app.dependency_overrides[get_db]())
    load_store_catalog(db)
    quote = create_quote(db, "naturesfresh", "chat-1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 2}
    ])
    order = place_order(db, "naturesfresh", "chat-1", quote["quote_id"],
                        "Bilal", "03001234567", "haan")
    db.close()

    receipt = client.get(
        f"/orders/{order['order_id']}/receipt", params={"session_id": "chat-1"}
    ).json()
    assert receipt["total"] == 800
    assert receipt["items"][0]["unit_price"] == 400
    assert receipt["phone"] == "0300•••4567"
    assert receipt["store"]["name"] == "Nature's Fresh Organic Store"
    assert "not a tax invoice" in receipt["note"]

    other = client.get(
        f"/orders/{order['order_id']}/receipt", params={"session_id": "chat-2"}
    )
    assert other.status_code == 404
def test_small_talk_needs_no_llm():
    from app.services.chatbot import quick_reply

    assert "Hello" in quick_reply("hlo", "english")
    assert "Alaikum" in quick_reply("Assalam-o-Alaikum!", "english")
    assert quick_reply("ok", "english") is None
    assert quick_reply("hello, desi ghee?", "english") is None


def test_rate_limit_uses_backup_model(monkeypatch):
    from types import SimpleNamespace

    import httpx
    from openai import RateLimitError

    from app.services import chatbot

    calls = []

    def fake_create(**options):
        calls.append(options["model"])
        if options["model"] == "main":
            response = httpx.Response(429, request=httpx.Request("POST", "http://test"))
            raise RateLimitError("limit", response=response, body=None)
        return SimpleNamespace(headers={}, parse=lambda: "ok")

    raw = SimpleNamespace(create=fake_create)
    fake_client = SimpleNamespace(responses=SimpleNamespace(with_raw_response=raw))
    monkeypatch.setattr(chatbot, "client", fake_client)
    monkeypatch.setattr(chatbot, "OPENAI_MODEL", "main")
    monkeypatch.setattr(chatbot, "FALLBACK_MODEL", "backup")
    monkeypatch.setattr(chatbot, "primary_blocked_until", 0.0)

    assert chatbot.create_response("test", input="hi") == "ok"
    assert chatbot.create_response("test", input="hi") == "ok"
    assert calls == ["main", "backup", "backup"]   # doosri dafa main ko chhera nahi
def test_price_note_uses_customer_language(monkeypatch):
    from app.services import chatbot

    monkeypatch.setattr(chatbot, "current_business", lambda: {
        "price_note": "Prices may change.",
        "price_note_translations": {"roman_urdu": "Qeematein badal sakti hain."},
    })
    answer = "Desi Ghee Rs 3300. Prices may change."
    assert chatbot.localize_price_note(answer, "roman_urdu").endswith("badal sakti hain.")
    assert chatbot.localize_price_note(answer, "english") == answer


# ---------- Delivery tests (Day 9) ----------

def test_delivery_charge_from_address():
    from app.services.delivery import delivery_charge

    def fee(address):
        return delivery_charge("naturesfresh", address)["fee"]

    assert fee("House 12, Street 5, G-9/4 Islamabad") == 200
    assert fee("house 3 street 2 g10 markaz") == 200
    assert fee("E 11/2, Islamabad") == 100
    assert fee("Bahria Phase 7") == 500
    assert fee("DHA Phase 5, Lahore") is None
    assert fee("House 1, D-13 Islamabad") is None
    assert fee("G-9 ya E-11") is None


def test_delivery_charge_tool(monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    assert tools.get_delivery_charge(None, "G-9/4")["fee"] == 200
    assert tools.get_delivery_charge(None, "D-13")["fee"] is None
    assert len(tools.get_delivery_charge(None, "")["zones"]) == 4


def test_delivery_is_in_the_total_and_receipt(db_session):
    from app.services.orders import receipt_dict

    load_store_catalog(db_session)
    address = "House 12, Street 5, G-9/4 Islamabad"
    quote = create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1}
    ], address=address)
    assert quote["items_total"] == 400
    assert quote["total"] == 600

    order = place_order(db_session, "naturesfresh", "s1", None, "Ali", "03001234567", "haan")
    assert order["total"] == 600
    assert "address" not in order

    receipt = receipt_dict(
        db_session.get(StoreOrder, order["order_id"]), {"display_name": "Test Store"}
    )
    assert receipt["address"] == address
    assert receipt["delivery_fee"] == 200


def test_order_tool_needs_an_address(db_session, monkeypatch):
    monkeypatch.setenv("BUSINESS_NAME", "naturesfresh")
    load_store_catalog(db_session)
    create_quote(db_session, "naturesfresh", "s1", [
        {"product_id": "TARAMIRA-OIL-250-ML", "quantity": 1}
    ])
    context = {"session_id": "s1", "last_user_message": "haan"}
    args = json.dumps({"customer_name": "Ali", "phone": "03001234567"})

    result = run_tool("place_order", args, db_session, context)
    assert "address" in result["problems"][0]
    assert db_session.query(StoreOrder).count() == 0


def test_house_no_is_not_a_refusal():
    assert is_confirmation("House No 12, G-9/4, haan confirm")
    assert not is_confirmation("no, haan mat karo")


def test_do_at_the_end_means_give():
    two = [{"product_id": "X", "quantity": 2}]
    assert tools.fix_do_quantity(two, "taramira oil 250 ml do")[0]["quantity"] == 1
    assert tools.fix_do_quantity(two, "do bottle taramira oil")[0]["quantity"] == 2
    assert tools.fix_do_quantity(two, "2 kar do")[0]["quantity"] == 2


def test_address_keeps_the_chat_language():
    history = [{"role": "user", "content": "taramira oil 250 ml do"}]
    message = "Ali 03001234567, House No 12, Street 5, G-9/4 Islamabad"
    assert "wrote in Roman Urdu" in script_instruction(message, history)
