import os
from urllib.parse import urlparse

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

LOCAL_DEFAULT = "postgresql://postgres:postgres@localhost:5432/aivoa"

# .strip() removes stray spaces/newlines; the second strip removes accidental quotes
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip().strip('"').strip("'")

if not DATABASE_URL:
    # Render sets RENDER=true automatically. On Render, fail loudly instead of
    # silently falling back to a localhost database that doesn't exist there.
    if os.environ.get("RENDER"):
        raise RuntimeError(
            "DATABASE_URL is not set. Add it under Render > Environment, then redeploy."
        )
    DATABASE_URL = LOCAL_DEFAULT

# Some providers hand out "postgres://", which SQLAlchemy 2 doesn't accept
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Safe to log: hostname only, never the password
print(f"[db] connecting to host: {urlparse(DATABASE_URL).hostname}")

# pool_pre_ping reconnects if Neon closed an idle connection
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
