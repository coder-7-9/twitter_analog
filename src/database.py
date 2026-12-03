import os

from flask import g
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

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


def teardown_db(exception=None):
    """Зкрытие сессии"""
    db = g.pop('db', None)
    if db is not None:
        db.close()
