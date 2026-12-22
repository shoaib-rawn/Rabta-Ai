import json
import sys

from app.database import Base, SessionLocal, engine
from app.models import KnowledgeChunk
from app.services.rag import EMBEDDING_MODEL, build_chunks, embed_texts


def index_business(db, business):
    chunks = build_chunks(business)
    if not chunks:
        return 0

    vectors = embed_texts([chunk["text"] for chunk in chunks])

    db.query(KnowledgeChunk).filter(KnowledgeChunk.business == business).delete()

    for chunk, vector in zip(chunks, vectors):
        db.add(KnowledgeChunk(
            business=business,
            source=chunk["source"],
            heading=chunk["heading"],
            text=chunk["text"],
            embedding=json.dumps(vector),
            embedding_model=EMBEDDING_MODEL,
        ))

    db.commit()
    return len(chunks)


def main():
    business = sys.argv[1] if len(sys.argv) > 1 else "pakshop"

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        count = index_business(db, business)
        print(f"Indexed {count} chunks for '{business}' using {EMBEDDING_MODEL}.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
