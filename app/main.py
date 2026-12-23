import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import chat, complaints, documents, history
from app.database import Base, engine
from app import models
from app.routers import chat, history, documents
from app.services.chatbot import BUSINESS_NAME, PROMPT_VERSION

load_dotenv()

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Rabta AI",
    description="Multi-business AI customer support platform",
    version="2.1.0"
)

allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(history.router)
app.include_router(documents.router)
app.include_router(complaints.router)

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
