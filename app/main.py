import os
import time
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

import app.models  # noqa: E402,F401  (tables register karne ke liye)
from app.database import Base, engine  # noqa: E402
from app.routers import admin, business, chat, history, orders, products  # noqa: E402
from app.services import rag  # noqa: E402

# PostgreSQL ki tables Alembic banata hai, create_all sirf local SQLite ke liye
if engine.dialect.name == "sqlite":
    Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"[STARTUP] Database: {engine.dialect.name}")
    warmup = os.getenv("WARMUP_EMBEDDINGS", "true").lower() == "true"
    if warmup and rag.EMBEDDING_PROVIDER == "local":
        started = time.perf_counter()
        rag.embed_texts(["warm up"])
        print(f"[STARTUP] Embedding model ready in {time.perf_counter() - started:.1f}s")
    yield


app = FastAPI(title="Rabta AI", lifespan=lifespan)

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(history.router)
app.include_router(business.router)
app.include_router(admin.router)
app.include_router(products.router)
app.include_router(orders.router)

# PakShop ke purane demos: import bhi tab hi, jab switch on ho (CrewAI bhaari hai)
if os.getenv("ENABLE_LEGACY_DEMOS", "false").lower() == "true":
    from app.routers import complaints, documents

    legacy_tags = ["Legacy demos (PakShop)"]
    app.include_router(documents.router, tags=legacy_tags)
    app.include_router(complaints.router, tags=legacy_tags)


@app.get("/")
def home():
    return {
        "app": "Rabta AI",
        "business": os.getenv("BUSINESS_NAME", "pakshop"),
        "prompt_version": os.getenv("PROMPT_VERSION", "v5"),
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
