FROM python:3.11-slim

WORKDIR /app

# Копируем и устанавливаем базовые зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Принудительно ставим pydantic прямо в слое Docker, игнорируя кэш
RUN pip install --no-cache-dir pydantic==2.7.4

# Копируем исходный код и статику фронтенда
COPY ./src /app/src
COPY ./static /app/static

# Создаем директорию для хранения загружаемых картинок пользователей
RUN mkdir -p /app/static/images

EXPOSE 80

CMD ["python", "src/main.py"]
