import os

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import create_engine, pool

import app.models  # noqa: F401  (saari tables Base mein register hon)
from app.database import Base

load_dotenv()

url = os.getenv("MIGRATION_DATABASE_URL")
if not url:
    raise RuntimeError("MIGRATION_DATABASE_URL is missing in .env")

# SQLAlchemy ko batao ke naya psycopg driver istemal kare
url = url.replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(url, poolclass=pool.NullPool)

with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()
