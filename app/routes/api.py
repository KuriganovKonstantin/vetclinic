from fastapi import APIRouter
from fastapi.params import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.cats import Cats
from app.models.users import Users
from app.schemas import CatsIn, CatsOut

router = APIRouter()


@router.post("/api/cats", response_model=CatsOut, status_code=201)
def create_cat(
        payload: CatsIn,
        db: Session = Depends(get_db),
        user: Users = Depends(require_role("admin")),
) -> Cats:
    """Создаёт нового кота и возвращает его данные в JSON.

    Args:
        payload: Проверенные данные нового кота.
        db: Сессия базы данных.
        user: Пользователь с ролью admin.

    Returns:
        cat: Созданная карточка кота.
    """

    cat = Cats(**payload.model_dump(), updated_by_id=user.id)
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat
