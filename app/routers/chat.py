from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import ChatRequest, ChatResponse
from app.services.chat_service import handle_chat

router = APIRouter(tags=["Chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    conversation = handle_chat(db, request.session_id, request.message)
    return {
        "session_id": request.session_id,
        "answer": conversation.response,
        "conversation_id": conversation.id,
    }
