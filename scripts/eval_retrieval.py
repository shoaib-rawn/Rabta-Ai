import json
from collections import defaultdict
from pathlib import Path

from app.database import SessionLocal
from app.services.rag import search_knowledge

CASES_FILE = Path(__file__).resolve().parent.parent / "eval" / "retrieval_cases.json"


def main():
    cases = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    stats = defaultdict(lambda: {"total": 0, "hit1": 0, "hit3": 0, "rr": 0.0})

    db = SessionLocal()
    try:
        for case in cases:
            results = search_knowledge(db, "pakshop", case["query"], top_k=3)
            found = [(r["source"], r["heading"]) for r in results]
            expected = (case["expected_source"], case["expected_heading"])

            rank = found.index(expected) + 1 if expected in found else None

            for group in ("all", case["language"]):
                s = stats[group]
                s["total"] += 1
                s["hit1"] += 1 if rank == 1 else 0
                s["hit3"] += 1 if rank else 0
                s["rr"] += 1 / rank if rank else 0.0

            status = f"rank {rank}" if rank else "MISS"
            print(f"{status:7}  [{case['language']:10}]  {case['query']}")
    finally:
        db.close()

    print("\nGroup         Hit@1   Hit@3    MRR")
    for group, s in stats.items():
        n = s["total"]
        print(f"{group:12} {s['hit1'] / n:6.0%} {s['hit3'] / n:7.0%} {s['rr'] / n:7.2f}")


if __name__ == "__main__":
    main()
