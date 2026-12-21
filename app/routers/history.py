from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Conversation
from app.schemas import ConversationResponse, RatingRequest

router = APIRouter(tags=["Conversation History"])


@router.get("/history/{session_id}", response_model=list[ConversationResponse])
def get_history(session_id: str, db: Session = Depends(get_db)):
    conversations = (
        db.query(Conversation)
        .filter(Conversation.session_id == session_id)
        .order_by(Conversation.id)
        .all()
    )
    return conversations  


@router.delete("/history/{session_id}")
def delete_history(session_id: str, db: Session = Depends(get_db)):
    deleted_count = (
        db.query(Conversation)
        .filter(Conversation.session_id == session_id)
        .delete()
    )
    db.commit()

    if deleted_count == 0:
        raise HTTPException(status_code=404, detail="Conversation history not found")

    return {
        "message": "History deleted successfully",
        "deleted_records": deleted_count
    }


@router.patch("/conversations/{conversation_id}/rating")
def update_rating(conversation_id: int, request: RatingRequest, db: Session = Depends(get_db)):
    conversation = db.get(Conversation, conversation_id)

    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    conversation.rating = request.rating
    db.commit()

    return {
        "conversation_id": conversation_id,
        "rating": conversation.rating
    }
