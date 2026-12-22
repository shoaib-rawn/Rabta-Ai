import math
import os
from pathlib import Path
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
from app.models import KnowledgeChunk
KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent / "knowledge"

MAX_CHUNK_WORDS = 120
OVERLAP_WORDS = 20

EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "local")
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

_local_model = None
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "3"))
RAG_MIN_SCORE = float(os.getenv("RAG_MIN_SCORE", "0.35"))

def split_long_text(text, max_words=MAX_CHUNK_WORDS, overlap=OVERLAP_WORDS):
    words = text.split()
    if len(words) <= max_words:
        return [text]

    pieces = []
    start = 0
    while start < len(words):
        end = start + max_words
        pieces.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = end - overlap
    return pieces


def chunk_markdown(text, source):
    title_line, _, rest = text.strip().partition("\n")
    title = title_line.lstrip("# ").strip()

    chunks = []
    for section in rest.split("\n## "):
        section = section.strip()
        if not section:
            continue

        heading, _, body = section.partition("\n")
        heading = heading.lstrip("# ").strip()
        body = " ".join(body.split())
        if not body:
            continue

        for piece in split_long_text(body):
            chunks.append({
                "source": source,
                "heading": heading,
                "text": f"{title} > {heading}\n{piece}",
            })
    return chunks


def load_documents(business):
    folder = KNOWLEDGE_DIR / business
    documents = []
    for path in sorted(folder.glob("*.md")):
        documents.append({"source": path.name, "text": path.read_text(encoding="utf-8")})
    return documents


def build_chunks(business):
    chunks = []
    for document in load_documents(business):
        chunks.extend(chunk_markdown(document["text"], document["source"]))
    return chunks


def get_local_model():
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer
        _local_model = SentenceTransformer(EMBEDDING_MODEL)
    return _local_model


def embed_texts(texts):
    if EMBEDDING_PROVIDER == "openai":
        client = OpenAI()
        response = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
        return [item.embedding for item in response.data]

    if EMBEDDING_PROVIDER == "local":
        model = get_local_model()
        vectors = model.encode(texts)
        return [vector.tolist() for vector in vectors]

    raise ValueError(
        f"Unknown EMBEDDING_PROVIDER: {EMBEDDING_PROVIDER!r}. Use 'local' or 'openai'."
    )


def cosine_similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
def search_knowledge(db, business, query, top_k=RAG_TOP_K, min_score=RAG_MIN_SCORE):
    rows = db.query(KnowledgeChunk).filter(KnowledgeChunk.business == business).all()
    if not rows:
        return []

    if any(row.embedding_model != EMBEDDING_MODEL for row in rows):
        raise RuntimeError(
            f"Knowledge for '{business}' was indexed with a different embedding model. "
            f"Run: python -m app.index_knowledge {business}"
        )

    query_vector = embed_texts([query])[0]

    scored = []
    for row in rows:
        score = cosine_similarity(query_vector, json.loads(row.embedding))
        if score >= min_score:
            scored.append({
                "source": row.source,
                "heading": row.heading,
                "text": row.text,
                "score": round(score, 3),
            })

    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:top_k]
