import os

from flask import Blueprint, request, jsonify, g
from pydantic import ValidationError
from src.database import SessionLocal
from src.models import UserModel, TweetModel
from src.schemas import TweetCreate, ProfileResponse


api_bp = Blueprint("api", __name__, url_prefix="/api")

@api_bp.errorhandler(Exception)
def handle_error(e: Exception):
    """Глобальный обработчик ошибок"""
    message = getattr(e, 'description', str(e))
    return jsonify({
        "result": False,
        "error_type": e.__class__.__name__,
        "error_message": message
    }), 400

@api_bp.before_request
def authenticate():
    """Проверка api-key перед каждым запросом к API с безопасным закрытием сессии."""
    api_key = request.headers.get("api-key")
    if not api_key:
        return jsonify({"result": False, "error_type": "AuthError", "error_message": "Missing api-key"}), 401
    
    db = SessionLocal()
    try:
        user = db.query(UserModel).filter_by(api_key=api_key).first()
        if not user:
            return jsonify({"result": False, "error_type": "AuthError", "error_message": "Invalid api-key"}), 401
        g.current_user_id = user.id
    finally:
        db.close()

@api_bp.route("/tweets", methods=["POST"])
@api_bp.route("/tweets/", methods=["POST"])
def create_tweet():
    json_data = request.get_json() or {}
    try:
        validated_data = TweetCreate(**json_data)
    except ValidationError as e:
        return jsonify({"result": False, "error_type": "ValidationError", "error_message": str(e.errors())}), 400

    db = SessionLocal()
    try:
        tweet = TweetModel(
            tweet_data=validated_data.tweet_data,
            tweet_media_ids=validated_data.tweet_media_ids,
            author_id=g.current_user_id
        )
        db.add(tweet)
        db.commit()
        return jsonify({"result": True, "tweet_id": tweet.id}), 201
    finally:
        db.close()

@api_bp.route("/tweets/<int:tweet_id>", methods=["DELETE"])
def delete_tweet(tweet_id: int):
    db = SessionLocal()
    try:
        tweet = db.query(TweetModel).filter_by(id=tweet_id).first()
        if not tweet:
            return jsonify({"result": False, "error_type": "NotFound", "error_message": "Tweet not found"}), 404
        if tweet.author_id != g.current_user_id:
            return jsonify({"result": False, "error_type": "Forbidden", "error_message": "Not your tweet"}), 403
        db.delete(tweet)
        db.commit()
        return jsonify({"result": True})
    finally:
        db.close()


@api_bp.route("/tweets", methods=["GET"])
@api_bp.route("/tweets/", methods=["GET"])
def get_feed():
    db = SessionLocal()
    try:
        user = db.query(UserModel).filter_by(id=g.current_user_id).first()
        following_ids = [u.id for u in user.following] + [g.current_user_id]
        
        # загружаем твиты подписок и сортируем по количеству лайков 
        from sqlalchemy import func
        tweets = db.query(TweetModel)\
            .filter(TweetModel.author_id.in_(following_ids))\
            .outerjoin(TweetModel.likes)\
            .group_by(TweetModel.id)\
            .order_by(func.count(UserModel.id).desc(), TweetModel.id.desc())\
            .all()
        
        result = []
        for t in tweets:
            result.append({
                "id": t.id,
                "content": t.tweet_data,
                "attachments": [f"/media/{m_id}.jpg" for m_id in t.tweet_media_ids] if t.tweet_media_ids else [],
                "author": {"id": t.author.id, "name": t.author.name},
                "likes": [{"user_id": u.id, "name": u.name} for u in t.likes]
            })
        return jsonify({"result": True, "tweets": result})
    finally:
        db.close()


@api_bp.route("/tweets/<int:tweet_id>/likes", methods=["POST"])
@api_bp.route("/tweets/<int:tweet_id>/likes/", methods=["POST"])
def add_like(tweet_id: int):
    """Лайк на твит"""
    db = SessionLocal()
    try:
        tweet = db.query(TweetModel).filter_by(id=tweet_id).first()
        if not tweet:
            return jsonify({"result": False, "error_type": "NotFound", "error_message": "Tweet not found"}), 404
        
        user = db.query(UserModel).filter_by(id=g.current_user_id).first()
        if user not in tweet.likes:
            tweet.likes.append(user)
            db.commit()
        return jsonify({"result": True}), 201
    finally:
        db.close()

@api_bp.route("/tweets/<int:tweet_id>/likes", methods=["DELETE"])
@api_bp.route("/tweets/<int:tweet_id>/likes/", methods=["DELETE"])
def remove_like(tweet_id: int):
    """Анлайк с твита"""
    db = SessionLocal()
    try:
        tweet = db.query(TweetModel).filter_by(id=tweet_id).first()
        if not tweet:
            return jsonify({"result": False, "error_type": "NotFound", "error_message": "Tweet not found"}), 404
        
        user = db.query(UserModel).filter_by(id=g.current_user_id).first()
        if user in tweet.likes:
            tweet.likes.remove(user)
            db.commit()
        return jsonify({"result": True}), 200
    finally:
        db.close()


@api_bp.route("/users/<int:user_id>/follow", methods=["POST"])
@api_bp.route("/users/<int:user_id>/follow/", methods=["POST"])
def follow(user_id: int):
    """Пользователь может зафоловить другого пользователя"""
    db = SessionLocal()
    try:
        me = db.query(UserModel).filter_by(id=g.current_user_id).first()
        target = db.query(UserModel).filter_by(id=user_id).first()
        
        if not target:
            return jsonify({"result": False, "error_type": "NotFound", "error_message": "User not found"}), 404
            
        if target and target not in me.following:
            me.following.append(target)
            db.commit()
            
        return jsonify({"result": True}), 200  # Возвращаем строго по ТЗ
    finally:
        db.close()

@api_bp.route("/users/<int:user_id>/follow", methods=["DELETE"])
@api_bp.route("/users/<int:user_id>/follow/", methods=["DELETE"])  # Добавили поддержку слэша по фронтенду
def unfollow(user_id: int):
    """Пользователь может убрать подписку"""
    db = SessionLocal()
    try:
        me = db.query(UserModel).filter_by(id=g.current_user_id).first()
        target = db.query(UserModel).filter_by(id=user_id).first()
        
        if not target:
            return jsonify({"result": False, "error_type": "NotFound", "error_message": "User not found"}), 404
            
        if target and target in me.following:
            me.following.remove(target)
            db.commit()
            
        return jsonify({"result": True}), 200
    finally:
        db.close()


@api_bp.route("/users/me", methods=["GET"])
@api_bp.route("/users/me/", methods=["GET"])
def my_profile():
    db = SessionLocal()
    try:
        user = db.query(UserModel).filter_by(id=g.current_user_id).first()
        
        return jsonify({
            "result": True,
            "user": {
                "id": user.id,
                "name": user.name,
                "followers": [{"id": u.id, "name": u.name} for u in user.followers],
                "following": [{"id": u.id, "name": u.name} for u in user.following]
            }
        })
    finally:
        db.close()

@api_bp.route("/users/<int:user_id>", methods=["GET"])
def get_user_profile(user_id: int):
    db = SessionLocal()
    try:
        user = db.query(UserModel).filter_by(id=user_id).first()
        if not user:
            return jsonify({"result": False, "error_type": "NotFound", "error_message": "User not found"}), 404
        
        return jsonify({
            "result": True,
            "user": {
                "id": user.id,
                "name": user.name,
                "followers": [{"id": u.id, "name": u.name} for u in user.followers],
                "following": [{"id": u.id, "name": u.name} for u in user.following]
            }
        })
    finally:
        db.close()

import os
from flask import current_app, request, jsonify


@api_bp.route("/media", methods=["POST"])
@api_bp.route("/media/", methods=["POST"])
@api_bp.route("/medias", methods=["POST"])
@api_bp.route("/medias/", methods=["POST"])
def upload_media():
    """Загрузка изображения для твита"""
    from flask import request, jsonify, current_app
    import uuid
    import os

    if 'file' not in request.files:
        return jsonify({"result": False, "error_type": "BadRequest", "error_message": "No file part"}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({"result": False, "error_type": "BadRequest", "error_message": "No selected file"}), 400

    db = SessionLocal()
    try:
        media_id = int(uuid.uuid4().int & (1<<31)-1)
        filename = f"{media_id}.jpg"
        
        images_dir = os.path.join(current_app.static_folder, 'images')
        file_path = os.path.join(images_dir, filename)
        
        file.save(file_path)
        
        return jsonify({
            "result": True,
            "media_id": media_id,
            "media_ids": [media_id]
        }), 200
    except Exception as e:
        return jsonify({"result": False, "error_type": "ServerError", "error_message": str(e)}), 500
    finally:
        db.close()

