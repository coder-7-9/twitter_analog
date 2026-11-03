import pytest
from flask import Flask
from unittest.mock import MagicMock, patch
from pydantic import ValidationError
from src.routes import api_bp

# Создаем копию нашего приложения для тестов
@pytest.fixture
def app():
    app = Flask(__name__)
    app.register_blueprint(api_bp)
    return app

# Создаем виртуального клиента, который будет "кликать" по ссылкам (делать запросы)
@pytest.fixture
def client(app):
    return app.test_client()

# Создаем поддельную базу данных, чтобы не портить настоящую
@pytest.fixture
def mock_db():
    with patch("src.routes.SessionLocal") as mock_session_local:
        mock_session = MagicMock()
        mock_session_local.return_value = mock_session
        yield mock_session

# Автоматически создаем поддельного пользователя
@pytest.fixture
def mock_user_auth(mock_db):
    mock_user = MagicMock(id=1)
    mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user
    return mock_user


def test_authenticate_missing_api_key(client):
    """Если забыли передать ключ 'api-key', то нас не пустят (ошибка 401)"""
    response = client.get("/api/users/me")
    assert response.status_code == 401
    assert response.get_json()["error_message"] == "Missing api-key"



def test_authenticate_invalid_api_key(client, mock_db):
    """Если передали неправильный ключ, то нас тоже не пустят (ошибка 401)"""
    mock_db.query.return_value.filter_by.return_value.first.return_value = None
    response = client.get("/api/users/me", headers={"api-key": "invalid"})
    assert response.status_code == 401


def test_create_tweet_success(client, mock_db):
    """Успешное создание твита (код 201)"""
    mock_user = MagicMock(id=1)
    mock_db.query.return_value.filter_by.return_value.first.return_value = mock_user

    with patch("src.routes.TweetCreate") as mock_pydantic:
        mock_instance = MagicMock(tweet_data="Привет!", tweet_media_ids=[])
        mock_pydantic.return_value = mock_instance

        with patch("src.routes.TweetModel") as mock_tweet_model:
            mock_tweet = MagicMock(id=42)
            mock_tweet_model.return_value = mock_tweet

            response = client.post("/api/tweets", json={"tweet_data": "Привет!"}, headers={"api-key": "test"})
            assert response.status_code == 201
            assert response.get_json()["tweet_id"] == 42


def test_delete_tweet_success(client, mock_db, mock_user_auth):
    """Успешное удаление своего твита"""
    mock_tweet = MagicMock(id=10, author_id=1) # Твит принадлежит нам (id=1)
    mock_db.query.return_value.filter_by.return_value.first.side_effect = [mock_user_auth, mock_tweet]

    response = client.delete("/api/tweets/10", headers={"api-key": "test"})
    assert response.status_code == 200
    assert response.get_json()["result"] is True


def test_add_like_success(client, mock_db, mock_user_auth):
    """Успешная установка лайка на твит"""
    mock_tweet = MagicMock(id=5, likes=[])
    mock_db.query.return_value.filter_by.return_value.first.side_effect = [mock_user_auth, mock_tweet, mock_user_auth]

    response = client.post("/api/tweets/5/likes", headers={"api-key": "test"})
    assert response.status_code == 201
    assert mock_user_auth in mock_tweet.likes


def test_remove_like_success(client, mock_db, mock_user_auth):
    """Успешное удаление лайка с твита"""
    mock_tweet = MagicMock(id=5, likes=[mock_user_auth])
    mock_db.query.return_value.filter_by.return_value.first.side_effect = [mock_user_auth, mock_tweet, mock_user_auth]

    response = client.delete("/api/tweets/5/likes", headers={"api-key": "test"})
    assert response.status_code == 200
    assert mock_user_auth not in mock_tweet.likes


def test_follow_user_success(client, mock_db, mock_user_auth):
    """Успешная подписка на другого пользователя"""
    mock_target_user = MagicMock(id=2)
    mock_user_auth.following = []
    mock_db.query.return_value.filter_by.return_value.first.side_effect = [mock_user_auth, mock_user_auth, mock_target_user]

    response = client.post("/api/users/2/follow", headers={"api-key": "test"})
    assert response.status_code == 200
    assert mock_target_user in mock_user_auth.following


def test_unfollow_user_success(client, mock_db, mock_user_auth):
    """Успешная отписка от пользователя"""
    mock_target_user = MagicMock(id=2)
    mock_user_auth.following = [mock_target_user]
    mock_db.query.return_value.filter_by.return_value.first.side_effect = [mock_user_auth, mock_user_auth, mock_target_user]

    response = client.delete("/api/users/2/follow", headers={"api-key": "test"})
    assert response.status_code == 200
    assert mock_target_user not in mock_user_auth.following


def test_my_profile_success(client, mock_db, mock_user_auth):
    """Успешное получение данных своего профиля"""
    mock_user_auth.name = "Галина"
    mock_user_auth.followers = []
    mock_user_auth.following = []
    mock_db.query.return_value.filter_by.return_value.first.side_effect = [mock_user_auth, mock_user_auth]

    response = client.get("/api/users/me", headers={"api-key": "test"})
    assert response.status_code == 200
    assert response.get_json()["user"]["name"] == "Галина"


def test_global_exception_handler(client, mock_db):
    """Если база данных сломается, сработает обработчик ошибок"""
    mock_db.query.side_effect = Exception("БД упала")

    response = client.get("/api/users/me", headers={"api-key": "test"})
    assert response.status_code == 400
    assert response.get_json()["error_message"] == "БД упала"
