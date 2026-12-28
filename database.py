from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base
from sqlalchemy.orm import sessionmaker



engine = create_engine("sqlite:///tasks.db")

Base= declarative_base()

SessionLocal= sessionmaker(engine)

def get_session():
    with SessionLocal() as session:
        yield session