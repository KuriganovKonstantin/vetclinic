from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.cats import Cats
from app.models.users import Users
from app.models.weighings import Weighings


def get_user_by_username(db: Session, username: str) -> Users | None:
    """Ищет пользователя по логину без учёта регистра.

    Args:
        db: Сессия базы данных.
        username: Логин пользователя.

    Returns:
        user: Найденный пользователь или None.
    """

    return db.scalar(select(Users).where(func.lower(Users.username) == username.lower()))


def create_user(db: Session, username: str, password_hash: str) -> Users:
    """Создаёт пользователя с ролью user.

    Args:
        db: Сессия базы данных.
        username: Логин нового пользователя.
        password_hash: Хеш пароля.

    Returns:
        user: Созданный пользователь.
    """

    user = Users(username=username, password=password_hash, role="user")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def get_cat_by_id(db: Session, cat_id: int) -> Cats | None:
    """Ищет карточку кота по идентификатору.

    Args:
        db: Сессия базы данных.
        cat_id: Идентификатор кота.

    Returns:
        cat: Карточка кота или None.
    """

    return db.scalar(select(Cats).where(Cats.id == cat_id))


def list_cats(db: Session) -> list[Cats]:
    """Возвращает всех котов по алфавиту.

    Args:
        db: Сессия базы данных.

    Returns:
        cats: Список карточек котов.
    """

    return list(db.scalars(select(Cats).order_by(Cats.name)))


def update_cat_by_id(db: Session, cat_id: int, cat_data: dict, user_id: int) -> Cats | None:
    """Обновляет карточку кота.

    Args:
        db: Сессия базы данных.
        cat_id: Идентификатор кота.
        cat_data: Новые кличка, порода и статус.
        user_id: Кто изменил карточку.

    Returns:
        cat: Обновлённая карточка или None.
    """

    cat = get_cat_by_id(db, cat_id)
    if cat is None:
        return None

    cat.name = cat_data["name"]
    cat.breed = cat_data["breed"]
    cat.status = cat_data["status"]
    cat.updated_by_id = user_id
    db.commit()
    return cat


def delete_cat_by_id(db: Session, cat_id: int) -> bool:
    """Удаляет карточку кота.

    Args:
        db: Сессия базы данных.
        cat_id: Идентификатор кота.

    Returns:
        deleted: True, если карточка была и удалена, иначе False.
    """

    cat = get_cat_by_id(db, cat_id)
    if cat is None:
        return False

    db.delete(cat)
    db.commit()
    return True


def get_clinic_summary(db: Session) -> dict:
    """Считает сводные числа для страницы статистики.

    Args:
        db: Сессия базы данных.

    Returns:
        summary: Словарь с общим числом котов, замерами и датой последнего замера.
    """

    total_cats = db.scalar(select(func.count()).select_from(Cats))
    on_treatment = db.scalar(
        select(func.count()).select_from(Cats).where(Cats.status == "на лечении")
    )
    measurements = db.scalar(select(func.count()).select_from(Weighings))
    last_measure = db.scalar(select(func.max(Weighings.measured_at)))

    return {
        "total_cats": total_cats or 0,
        "on_treatment": on_treatment or 0,
        "measurements": measurements or 0,
        "last_measure": last_measure,
    }


def get_clinic_stats(db: Session) -> list[dict]:
    """Считает средний, максимальный и минимальный вес по породам.

    Args:
        db: Сессия базы данных.

    Returns:
        stats: Список словарей со статистикой по каждой породе.
    """

    rows = db.execute(
        select(
            Cats.breed,
            func.count(func.distinct(Cats.id)),
            func.avg(Weighings.weight),
            func.max(Weighings.weight),
            func.min(Weighings.weight),
        )
        .join(Weighings, Weighings.cat_id == Cats.id, isouter=True)
        .group_by(Cats.breed)
        .order_by(Cats.breed)
    ).all()

    return [
        {
            "breed": breed,
            "cats": cats_count,
            "avg": avg_weight,
            "max": max_weight,
            "min": min_weight,
        }
        for breed, cats_count, avg_weight, max_weight, min_weight in rows
    ]
