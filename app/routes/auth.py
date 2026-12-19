import re

from fastapi import Request, APIRouter
from fastapi.params import Form, Depends
from fastapi.responses import HTMLResponse
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.auth import check_credentials, hash_password, login_user, logout_user
from app.database import get_db
from app.db_api import create_user, get_user_by_username
from app.templates import templates

router = APIRouter()

USERNAME_RE = re.compile(r"[A-Za-z0-9_]+")
USERNAME_MIN = 3
USERNAME_MAX = 50
PASSWORD_MIN = 6


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, error: str | None = None) -> HTMLResponse:
    """Открывает страницу входа.

    Args:
        request: Текущий запрос.
        error: Код ошибки для показа на странице.

    Returns:
        response: HTML-страница входа.
    """

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"error": error}
    )


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request) -> HTMLResponse:
    """Открывает страницу регистрации.

    Args:
        request: Текущий запрос.

    Returns:
        response: HTML-страница регистрации.
    """

    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"username": ""}
    )


@router.post("/api/register", response_class=HTMLResponse)
def register(
        request: Request,
        db: Session = Depends(get_db),
        username: str = Form(""),
        password: str = Form("")
):
    """Регистрирует нового пользователя и сразу авторизует его.

    Args:
        request: Текущий запрос.
        db: Сессия базы данных.
        username: Логин из формы.
        password: Пароль из формы.

    Returns:
        response: Страница с ошибкой или перенаправление на список котов.
    """

    # Логин и пароль проверяются вручную: при ошибке форма показывается снова.
    username = username.strip()

    error = None
    if not USERNAME_MIN <= len(username) <= USERNAME_MAX or not USERNAME_RE.fullmatch(username):
        error = (
            f"Логин: от {USERNAME_MIN} до {USERNAME_MAX} символов, "
            "только латинские буквы, цифры и подчёркивание."
        )
    # password.strip() отсекает пароль из одних пробелов.
    elif len(password.strip()) < PASSWORD_MIN:
        error = f"Пароль должен быть не короче {PASSWORD_MIN} символов."
    elif get_user_by_username(db, username) is not None:
        error = "Такой логин уже занят."

    if error is not None:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            status_code=400,
            context={"error": error, "username": username}
        )

    user = create_user(db, username, hash_password(password))

    response = RedirectResponse("/cats?msg=registered", status_code=302)
    login_user(db, response, user)
    return response


@router.post("/api/login", response_class=RedirectResponse)
def login(
        db: Session = Depends(get_db),
        username: str = Form(""),
        password: str = Form("")
) -> RedirectResponse:
    """Проверяет логин и пароль и открывает сессию.

    Args:
        db: Сессия базы данных.
        username: Логин из формы.
        password: Пароль из формы.

    Returns:
        response: Перенаправление на список котов или на страницу входа.
    """

    user = check_credentials(db, username.strip(), password)
    if user is None:
        return RedirectResponse("/login?error=wrong", status_code=302)
    response = RedirectResponse("/cats", status_code=302)
    login_user(db, response, user)
    return response


@router.post("/api/logout", response_class=RedirectResponse)
def logout(
        request: Request,
        db: Session = Depends(get_db),
) -> RedirectResponse:
    """Закрывает сессию пользователя.

    Args:
        request: Текущий запрос с cookie.
        db: Сессия базы данных.

    Returns:
        response: Перенаправление на страницу входа.
    """

    response = RedirectResponse("/login", status_code=302)
    logout_user(db, response, request)
    return response
