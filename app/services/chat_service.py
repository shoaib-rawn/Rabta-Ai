from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Conversation
from app.services.chatbot import generate_response

HISTORY_LIMIT = 5


def get_recent_history(db: Session, session_id: str):
    previous_records = (
        db.query(Conversation)
        .filter(Conversation.session_id == session_id)
        .order_by(Conversation.id.desc())
        .limit(HISTORY_LIMIT)
        .all()
    )
    previous_records.reverse()

    history = []
    for record in previous_records:
        history.append({"role": "user", "content": record.message})
        history.append({"role": "assistant", "content": record.response})

    return history


def handle_chat(db: Session, session_id: str, message: str):
    history = get_recent_history(db, session_id)

    answer = generate_response(
        message,
        history,
        db=db,
        context={
            "session_id": session_id,
            "last_user_message": message,
            "turn_started_at": datetime.utcnow(),
        },
    )

    conversation = Conversation(
        session_id=session_id,
        message=message,
        response=answer,
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation
