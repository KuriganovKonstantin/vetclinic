import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Пароль к базе хранится в .env, а не в коде, поэтому строка подключения берётся из переменной окружения.
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres@127.0.0.1:5432/student_stats",
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей SQLAlchemy."""


def get_db():
    """Отдаёт сессию базы данных и закрывает её после запроса.

    Yields:
        db: Сессия базы данных.
    """

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
