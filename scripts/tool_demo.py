from app.database import SessionLocal
from app.services.tools import run_tool

test_arguments = [
    '{"query": "free delivery threshold"}',
    '{"query": "how long to report damaged item"}',
    '{"query": "how to make pizza"}',
    '{"query": "   "}',
]

db = SessionLocal()
try:
    for raw_arguments in test_arguments:
        result = run_tool("search_policies", raw_arguments, db)
        print(f"\n{raw_arguments}")
        if result.get("found"):
            for item in result["results"]:
                print(f"  {item['score']:.3f}  {item['source']} > {item['heading']}")
        else:
            print(f"  {result}")
finally:
    db.close()
