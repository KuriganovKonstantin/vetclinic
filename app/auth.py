import hashlib
import secrets

from fastapi.params import Depends
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.database import get_db
from app.db_api import get_user_by_username
from app.models.sessions import Sessions
from app.models.users import Users


def hash_password(password: str) -> str:
    """Хеширует пароль алгоритмом SHA-256.

    Args:
        password: Пароль в открытом виде.

    Returns:
        password: Хеш пароля в шестнадцатеричном виде.
    """

    return hashlib.sha256(password.encode()).hexdigest()


def check_credentials(db: Session, username: str, password: str) -> Users | None:
    """Проверяет логин и пароль пользователя.

    Args:
        db: Сессия базы данных.
        username: Логин пользователя.
        password: Пароль в открытом виде.

    Returns:
        user: Пользователь, если данные подходят, иначе None.
    """

    user = get_user_by_username(db, username)
    if user is None or user.password != hash_password(password):
        return None
    return user


def login_user(db: Session, response: Response, user: Users) -> str:
    """Создаёт сессию в базе и ставит cookie пользователю.

    Args:
        db: Сессия базы данных.
        response: Ответ, в который ставится cookie.
        user: Пользователь, который вошёл.

    Returns:
        session_id: Идентификатор новой сессии.
    """

    session_id = secrets.token_hex(16)
    db.add(Sessions(session_id=session_id, user_id=user.id))
    response.set_cookie("session_id", session_id)
    db.commit()
    return session_id


def get_current_user(
        request: Request,
        db: Session = Depends(get_db),
) -> Users | None:
    """Возвращает пользователя по cookie-сессии.

    Args:
        request: Текущий запрос.
        db: Сессия базы данных.

    Returns:
        user: Пользователь сессии или None.
    """

    session_id = request.cookies.get("session_id")
    if not session_id:
        return None
    session = db.scalar(select(Sessions).where(Sessions.session_id == session_id))
    if not session:
        return None
    return session.user


def logout_user(db: Session, response: Response, request: Request) -> None:
    """Удаляет сессию из базы и стирает cookie.

    Args:
        db: Сессия базы данных.
        response: Ответ, в котором стирается cookie.
        request: Текущий запрос.
    """

    session_id = request.cookies.get("session_id")
    if session_id is not None:
        session = db.scalar(select(Sessions).where(Sessions.session_id == session_id))
        if session is not None:
            db.delete(session)
            db.commit()
    response.delete_cookie("session_id")
