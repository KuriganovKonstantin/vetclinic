from datetime import date

from sqlalchemy import select, func

import app.models  # noqa: F401 — регистрирует все таблицы в Base.metadata
from app.auth import hash_password
from app.database import Base, engine, SessionLocal
from app.models.cats import Cats
from app.models.users import Users
from app.models.weighings import Weighings

# (кличка, порода, статус, [замеры: (дата, вес, температура, упитанность)])
DEFAULT_CATS = [
    ("Барсик", "метис", "на лечении", [
        (date(2026, 11, 3), 4.6, 38.4, 5),
        (date(2026, 11, 10), 4.9, 38.6, 6),
        (date(2026, 11, 17), 5.1, 38.5, 6),
    ]),
    ("Мурка", "британская", "дома", [
        (date(2026, 11, 5), 4.2, 38.2, 7),
        (date(2026, 11, 19), 4.3, 38.3, 7),
    ]),
    ("Васька", "сибирская", "на лечении", [
        (date(2026, 11, 6), 5.8, 39.1, 6),
        (date(2026, 11, 20), 6.1, 38.8, 7),
    ]),
    ("Плюша", "персидская", "дома", [
        (date(2026, 11, 8), 3.9, 38.1, 6),
    ]),
    ("Тишка", "метис", "на лечении", [
        (date(2026, 11, 9), 3.4, 39.4, 4),
        (date(2026, 11, 22), 3.7, 38.9, 5),
    ]),
]

USERS = [
    ("admin", hash_password("12345"), "admin"),
    ("moderator", hash_password("qwerty"), "moderator"),
    ("user", hash_password("asdfg"), "user"),
]


def init_db() -> None:
    """Создаёт таблицы и наполняет базу тестовыми данными."""

    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Users)) == 0:
            for username, password, role in USERS:
                db.add(Users(username=username, password=password, role=role))
            db.commit()

        admin = db.scalar(select(Users).where(Users.username == "admin"))

        if db.scalar(select(func.count()).select_from(Cats)) == 0:
            for name, breed, status, weighings in DEFAULT_CATS:
                cat = Cats(
                    name=name,
                    breed=breed,
                    status=status,
                    updated_by_id=admin.id if admin else None,
                )
                for measured_at, weight, temperature, condition in weighings:
                    cat.weighings.append(
                        Weighings(
                            measured_at=measured_at,
                            weight=weight,
                            temperature=temperature,
                            condition_score=condition,
                        )
                    )
                db.add(cat)

        db.commit()

    print("База подготовлена: таблицы созданы, тестовые данные добавлены.")


if __name__ == "__main__":
    init_db()
