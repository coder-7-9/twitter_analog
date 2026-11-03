import os
from flask import g
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session


SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:my_password@localhost:5432/twitter_db"
)

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db() -> Session:
    """Возвращает сессию БД, привязанную к текущему запросу Flask."""
    if 'db' not in g:
        g.db = SessionLocal()
    return g.db

# Функция для закрытия сессии (ее вызовет Flask автоматически)
def teardown_db(exception=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()
