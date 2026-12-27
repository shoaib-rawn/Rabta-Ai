import sys

from app.database import SessionLocal
from app.services.chatbot import PROMPT_VERSION, SYSTEM_PROMPT, generate_response

message = " ".join(sys.argv[1:]) or "desi ghee 1 kg kitne ka hai?"
print(f"[PROMPT] {PROMPT_VERSION}, {len(SYSTEM_PROMPT)} characters")

db = SessionLocal()
try:
    reply = generate_response(
        message,
        [],
        db=db,
        context={"session_id": "debug", "last_user_message": message},
    )
    print("\nREPLY:", reply)
finally:
    db.close()
