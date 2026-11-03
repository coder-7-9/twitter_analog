
import os
from flask import Flask, send_from_directory, jsonify, request

from flask_cors import CORS
from src.database import Base, engine, SessionLocal, teardown_db
from src.models import UserModel
from src.routes import api_bp

# Настраиваем Flask так, чтобы папка static была корневой для статики
app = Flask(__name__, static_folder='../static', static_url_path='')
CORS(app)

# 1. РЕГИСТРИРУЕМ РОУТЫ БЭКЕНДА (/api/...)
app.register_blueprint(api_bp)


# 2. РАЗДАЧА КАРТИНОК ТВИТОВ из подпапки static/images
@app.route('/static/<path:filename>')
def serve_media(filename: str):
    images_dir = os.path.join(app.static_folder, 'images')
    return send_from_directory(images_dir, filename)


# ДОБАВИТЬ В src/main.py
@app.route('/media/<path:filename>')
def serve_tweet_images(filename: str):
    images_dir = os.path.join(app.static_folder, 'images')
    return send_from_directory(images_dir, filename)


@app.errorhandler(404)
def catch_all(e):
    if "api" in request.path or "static" in request.path:
        return jsonify({"result": False, "error_message": f"Not Found: {request.path}"}), 404
    return send_from_directory(app.static_folder, 'index.html')


app.teardown_appcontext(teardown_db)


def setup_initial_data() -> None:
    """Создание таблиц, демо-пользователей и папки для картинок."""
    Base.metadata.create_all(bind=engine)
    
    # Автоматически создаем папку для картинок внутри static, если её нет
    images_dir = os.path.join(app.static_folder, 'images')
    os.makedirs(images_dir, exist_ok=True)
    
    db = SessionLocal()
    
    test_user_exists = db.query(UserModel).filter_by(api_key="test").first()
    
    if not db.query(UserModel).first():
        db.add_all([
            UserModel(name="Директор", api_key="key_director"),
            UserModel(name="Разработчик", api_key="key_developer"),
            UserModel(name="Галина", api_key="test")
        ])
        db.commit()
    elif not test_user_exists:
        # Если база не пустая, но пользователя 'test' ещё нет — добавляем отдельно
        db.add(UserModel(name="Галина", api_key="test"))
        db.commit()
        
    db.close()


if __name__ == "__main__":
    setup_initial_data()
    app.run(host="0.0.0.0", port=80, debug=True)
