import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker

load_dotenv()

Base = declarative_base()

environment = os.getenv("ENVIRONMENT", "development").strip().lower()
database_url = os.getenv("DATABASE_URL", "").strip()

if not database_url:
    if environment in {"production", "prod", "staging"}:
        raise RuntimeError("DATABASE_URL must be set when ENVIRONMENT is production or staging")
    database_url = "sqlite:///tasks.db"

if database_url.startswith("postgres://"):
    database_url = "postgresql+psycopg://" + database_url.removeprefix("postgres://")
elif database_url.startswith("postgresql://"):
    database_url = "postgresql+psycopg://" + database_url.removeprefix("postgresql://")

engine_options = {"pool_pre_ping": True}
if database_url.startswith("sqlite://"):
    engine_options["connect_args"] = {"check_same_thread": False}

engine = create_engine(database_url, **engine_options)
SessionLocal = sessionmaker(bind=engine)


def get_session():
    with SessionLocal() as session:
        yield session


def initialize_database() -> None:
    """Create missing application tables without modifying existing records."""
    # Importing models here guarantees every mapped class is registered on the
    # shared Base before create_all, including when this module is used directly.
    import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
