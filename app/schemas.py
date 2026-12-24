from pydantic import BaseModel
from pydantic import Field
from pydantic import ConfigDict
from datetime import datetime


class ChatRequest(BaseModel):

    session_id: str = Field(
        min_length=1,
        max_length=100
    )

    message: str = Field(
        min_length=1,
        max_length=1000
    )


class ChatResponse(BaseModel):

    session_id: str
    answer: str
    conversation_id: int
  
class ConversationResponse(BaseModel):

    id: int
    session_id: str
    message: str
    response: str
    created_at: datetime
    rating: int | None = None
    model_config = ConfigDict(
        from_attributes=True
    )
class RatingRequest(BaseModel):
    rating: int = Field(ge=1, le=5)

class ComplaintRequest(BaseModel):
    complaint_text: str = Field(min_length=10, max_length=5000)
class ApprovalRequest(BaseModel):
    reviewer_name: str = Field(min_length=2, max_length=100)
    edited_reply: str | None = Field(default=None, max_length=2000)
    acknowledge_flags: bool = False
