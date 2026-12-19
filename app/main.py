from fastapi import FastAPI

from app.database import Base, engine
from app import models
from app.routers import chat, history,documents
from app.services.chatbot import BUSINESS_NAME, PROMPT_VERSION

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Rabta AI",
    description="Multi-business AI customer support platform",
    version="2.1.0"
)

app.include_router(chat.router)
app.include_router(history.router)
app.include_router(documents.router)

@app.get("/")
def home():
    return {
        "message": "Welcome to Rabta AI",
        "business": BUSINESS_NAME,
        "prompt_version": PROMPT_VERSION
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
