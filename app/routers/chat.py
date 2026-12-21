from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation
from app.schemas import ChatRequest, ChatResponse
from app.services.chatbot import generate_response

router = APIRouter(tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    # 1. Is session ke last 5 records database se nikalo
    previous_records = (
        db.query(Conversation)
        .filter(Conversation.session_id == request.session_id)
        .order_by(Conversation.id.desc())
        .limit(5)
        .all()
    )
    previous_records.reverse()

    # 2. Records ko OpenAI ke format mein convert karo
    history = []
    for record in previous_records:
        history.append({"role": "user", "content": record.message})
        history.append({"role": "assistant", "content": record.response})

    # 3. History + naya message OpenAI ko bhejo
    answer = generate_response(request.message, history)

    # 4. Naya conversation save karo
    conversation = Conversation(
        session_id=request.session_id,
        message=request.message,
        response=answer
    )
    db.add(conversation)
    db.commit()
#     1. RETRIEVE   →  purana context nikalo
# 2. FORMAT     →  AI ki zubaan mein badlo
# 3. GENERATE   →  AI se jawab lo
# 4. PERSIST    →  nateeja save karo

    return {"session_id": request.session_id, "answer": answer}
