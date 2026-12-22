from app.database import SessionLocal
from app.services.rag import RAG_MIN_SCORE, search_knowledge

queries = [
    "warranty kitni hai?",
    "kya 5000 se upar delivery free hai?",
    "damaged item kitne din mein report karna hai?",
    "jazzcash se payment ho jayegi?",
    "pizza kaise banta hai?",
]

print(f"Current threshold: {RAG_MIN_SCORE}")

db = SessionLocal()
try:
    for query in queries:
        print(f"\nQ: {query}")
        results = search_knowledge(db, "pakshop", query, min_score=0.0)
        for item in results:
            mark = "PASS " if item["score"] >= RAG_MIN_SCORE else "BELOW"
            print(f"  {mark} {item['score']:.3f}  {item['source']} > {item['heading']}")
finally:
    db.close()
