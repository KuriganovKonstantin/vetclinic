import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

import app.models  # noqa: F401 — регистрирует все таблицы в Base.metadata
from app.auth import get_current_user
from app.database import Base, get_db
from app.models.users import Users


@pytest.fixture
def cat_payload() -> dict:
    """Тестовые данные кота для запросов."""

    return {"name": "Барсик", "breed": "метис", "status": "на лечении"}


@pytest.fixture
def app():
    """Возвращает приложение FastAPI для тестов."""

    from app.main import app as application

    return application


@pytest.fixture
def db_session(tmp_path):
    """Создаёт временную базу SQLite и отдаёт сессию.

    Args:
        tmp_path: Временная папка теста.

    Yields:
        db: Сессия временной базы.
    """

    engine = create_engine(
        f"sqlite:///{tmp_path.as_posix()}/test.db",
    )

    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    try:
        yield SessionLocal()
    finally:
        engine.dispose()


@pytest.fixture
def client(app, db_session):
    """Создаёт тестовый клиент с подменой базы данных.

    Args:
        app: Приложение FastAPI.
        db_session: Сессия временной базы.

    Yields:
        client: Тестовый клиент.
    """

    def override_get_db():
        """Подменяет зависимость get_db на временную базу.

        Returns:
            db: Сессия временной базы.
        """

        return db_session

    pervious_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(pervious_overrides)


@pytest.fixture
def admin_client(client, app):
    """Создаёт клиент с авторизованным админом.

    Args:
        client: Тестовый клиент.
        app: Приложение FastAPI.

    Returns:
        client: Клиент с ролью admin.
    """

    admin = Users(id=1, username="admin", password="12345", role="admin")
    app.dependency_overrides[get_current_user] = lambda: admin
    return client
