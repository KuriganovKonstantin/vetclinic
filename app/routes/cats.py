from fastapi import Request, APIRouter, Form
from fastapi.params import Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.db_api import (
    delete_cat_by_id,
    get_cat_by_id,
    get_clinic_stats,
    get_clinic_summary,
    list_cats,
    update_cat_by_id,
)
from app.dependencies import require_role, require_user
from app.models.users import Users
from app.templates import templates

router = APIRouter()

STATUSES = ("на лечении", "дома")


@router.get("/cats", response_class=HTMLResponse)
def cats_page(
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_user),
        msg: str | None = None,
        error: str | None = None,
) -> HTMLResponse:
    """Показывает список всех котов.

    Args:
        request: Текущий запрос.
        db: Сессия базы данных.
        user: Авторизованный пользователь.
        msg: Код успешного действия.
        error: Код ошибки.

    Returns:
        response: HTML-страница со списком котов.
    """

    return templates.TemplateResponse(
        request=request,
        name="cats.html",
        context={
            "cats": list_cats(db),
            "user": user,
            "statuses": STATUSES,
            "msg": msg,
            "error": error,
        },
    )


@router.get("/cats/{cat_id}", response_class=HTMLResponse)
def cat_info(
        cat_id: int,
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_user),
) -> HTMLResponse:
    """Показывает карточку одного кота с замерами.

    Args:
        cat_id: Идентификатор кота.
        request: Текущий запрос.
        db: Сессия базы данных.
        user: Авторизованный пользователь.

    Returns:
        response: HTML-карточка кота или страница 404.
    """

    cat = get_cat_by_id(db, cat_id)
    if cat is None:
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            status_code=404,
            context={"user": user, "what": "Кот"},
        )

    return templates.TemplateResponse(
        request=request,
        name="cat.html",
        context={"cat": cat, "user": user},
    )


@router.get("/cats/{cat_id}/edit", response_class=HTMLResponse)
def cat_edit_page(
        cat_id: int,
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_role("moderator")),
) -> HTMLResponse:
    """Открывает форму редактирования кота.

    Args:
        cat_id: Идентификатор кота.
        request: Текущий запрос.
        db: Сессия базы данных.
        user: Пользователь с ролью не ниже moderator.

    Returns:
        response: HTML-форма или страница 404.
    """

    cat = get_cat_by_id(db, cat_id)
    if cat is None:
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            status_code=404,
            context={"user": user, "what": "Кот"},
        )

    return templates.TemplateResponse(
        request=request,
        name="cat_edit.html",
        context={"cat": cat, "user": user, "statuses": STATUSES, "error": None},
    )


@router.post("/cats/{cat_id}/edit", response_class=HTMLResponse)
def cat_edit(
        cat_id: int,
        request: Request,
        db: Session = Depends(get_db),
        name: str = Form(""),
        breed: str = Form(""),
        status: str = Form("на лечении"),
        user: Users = Depends(require_role("moderator")),
):
    """Сохраняет изменения карточки кота.

    Args:
        cat_id: Идентификатор кота.
        request: Текущий запрос.
        db: Сессия базы данных.
        name: Новая кличка.
        breed: Новая порода.
        status: Новый статус.
        user: Пользователь с ролью не ниже moderator.

    Returns:
        response: Карточка кота, форма с ошибкой или страница 404.
    """

    cat = get_cat_by_id(db, cat_id)
    if cat is None:
        return templates.TemplateResponse(
            request=request,
            name="404.html",
            status_code=404,
            context={"user": user, "what": "Кот"},
        )

    name = name.strip()
    breed = breed.strip() or "не указана"

    if not name or len(name) > 100 or len(breed) > 100 or status not in STATUSES:
        return templates.TemplateResponse(
            request=request,
            name="cat_edit.html",
            status_code=400,
            context={
                "cat": cat,
                "user": user,
                "statuses": STATUSES,
                "error": "Кличка должна быть от 1 до 100 символов, порода — до 100 символов, статус — из списка.",
            },
        )

    update_cat_by_id(db, cat_id, {"name": name, "breed": breed, "status": status}, user.id)
    return RedirectResponse(f"/cats/{cat_id}", status_code=302)


@router.post("/cats/{cat_id}/delete", response_class=RedirectResponse)
def cat_delete(
        cat_id: int,
        db: Session = Depends(get_db),
        user: Users = Depends(require_role("admin")),
) -> RedirectResponse:
    """Удаляет карточку кота.

    Args:
        cat_id: Идентификатор кота.
        db: Сессия базы данных.
        user: Пользователь с ролью admin.

    Returns:
        response: Перенаправление на список котов.
    """

    if not delete_cat_by_id(db, cat_id):
        return RedirectResponse("/cats?error=notfound", status_code=302)
    return RedirectResponse("/cats?msg=deleted", status_code=302)


@router.get("/stat", response_class=HTMLResponse)
def stat_page(
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_user),
) -> HTMLResponse:
    """Показывает страницу статистики по породам.

    Args:
        request: Текущий запрос.
        db: Сессия базы данных.
        user: Авторизованный пользователь.

    Returns:
        response: HTML-страница статистики.
    """

    return templates.TemplateResponse(
        request=request,
        name="stat.html",
        context={
            "stats": get_clinic_stats(db),
            "summary": get_clinic_summary(db),
            "user": user,
        },
    )
