from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from starlette.responses import RedirectResponse

from app.database import BASE_DIR
from app.routes.auth import router as auth_router
from app.routes.cats import router as cats_router
from app.routes.etl import router as etl_router
from app.routes.api import router as api_router
from app.templates import templates

app = FastAPI()

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

app.include_router(auth_router)
app.include_router(cats_router)
app.include_router(etl_router)
app.include_router(api_router)


@app.exception_handler(401)
def not_logged_in(request: Request, exc: HTTPException) -> RedirectResponse:
    """Обработчик ошибки 401: отправляет пользователя на вход.

    Args:
        request: Текущий запрос.
        exc: Исключение с кодом 401.

    Returns:
        RedirectResponse: Перенаправление на страницу входа.
    """

    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("session_id")
    return response


@app.exception_handler(403)
def forbidden(request: Request, exc: HTTPException):
    """Обработчик ошибки 403: показывает страницу с запретом доступа.

    Args:
        request: Текущий запрос.
        exc: Исключение с кодом 403.

    Returns:
        TemplateResponse: Страница 403 с нужной ролью.
    """

    return templates.TemplateResponse(
        request=request,
        name="403.html",
        status_code=403,
        context={"needed_role": exc.detail.get("needed_role")},
    )
