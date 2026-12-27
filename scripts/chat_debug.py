from app.database import SessionLocal
from app.services.chatbot import generate_response

db = SessionLocal()
try:
    reply = generate_response(
        "hlo",
        [],
        db=db,
        context={"session_id": "debug", "last_user_message": "hlo"},
    )
    print("\nREPLY:", reply)
finally:
    db.close()
