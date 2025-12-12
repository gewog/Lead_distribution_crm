FROM python:3.9

WORKDIR /app

# Устанавливаем Poetry
RUN pip install poetry

# Копируем зависимости
COPY pyproject.toml .
RUN poetry install --no-dev

# Копируем код
COPY . .

# Запускаем FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "80"]
