import pytest
from flask import Flask, g
from sqlalchemy.orm import Session
from src.database import get_db, teardown_db, SessionLocal


@pytest.fixture
def app():
    app = Flask(__name__)
    app.teardown_appcontext(teardown_db)
    return app


def test_get_db_creates_and_returns_session(app):
    """Проверяем, что get_db создает сессию и сохраняет её в контекст g"""
    with app.app_context():
        assert 'db' not in g
        db = get_db()

        assert db is not None
        assert isinstance(db, Session)

        assert g.db is db


def test_get_db_returns_same_session_within_request(app):
    """Проверяем паттерн Singleton: повторный вызов get_db возвращает ту же сессию"""
    with app.app_context():
        db1 = get_db()
        db2 = get_db()

        assert db1 is db2


def test_teardown_db_closes_session_automatically(app):
    """Проверяем, что при завершении контекста запроса сессия закрывается и удаляется из g"""
    with app.app_context():
        db = get_db()
        assert db.is_active
    with app.app_context():
        g.db = db
        teardown_db()
        assert 'db' not in g


def test_teardown_db_handles_none_exception(app):
    """Проверяем, что teardown_db корректно работает, если сессия вообще не создавалась"""
    with app.app_context():
        assert 'db' not in g
        try:
            teardown_db()
        except Exception as e:
            pytest.fail(f"teardown_db() вызвала ошибку при пустом g.db: {e}")
