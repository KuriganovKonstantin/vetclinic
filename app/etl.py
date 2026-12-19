import csv
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import BASE_DIR
from app.models.cats import Cats
from app.models.etl_run import EtlRun
from app.models.weighings import Weighings

DATA_DIR = BASE_DIR / "app" / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
SAMPLE_CSV = DATA_DIR / "sample" / "weighings.csv"

DATE_FORMAT = "%Y-%m-%d"
HEADERS = ("name", "breed", "measured_at", "weight", "temperature", "condition_score")


def extract_csv(path: Path) -> list[dict]:
    """Читает CSV-файл и возвращает список строк.

    Args:
        path: Путь к CSV-файлу.

    Returns:
        rows: Строки файла в виде словарей.
    """

    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse_date(value) -> date | None:
    """Разбирает дату в формате ГГГГ-ММ-ДД.

    Args:
        value: Строка с датой.

    Returns:
        parsed: Дата или None при ошибке.
    """

    text = (value or "").strip()
    try:
        return datetime.strptime(text, DATE_FORMAT).date()
    except ValueError:
        return None


def parse_number(value, low: float, high: float) -> float | None:
    """Разбирает число и проверяет его границы.

    Args:
        value: Строка с числом.
        low: Нижняя граница.
        high: Верхняя граница.

    Returns:
        number: Число в границах или None.
    """

    text = (value or "").replace(",", ".").strip()
    try:
        number = float(text)
    except ValueError:
        return None
    if low <= number <= high:
        return number
    return None


def parse_condition(value) -> int | None:
    """Разбирает оценку упитанности от 1 до 9.

    Args:
        value: Строка с оценкой.

    Returns:
        condition: Целое число от 1 до 9 или None.
    """

    number = parse_number(value, 1, 9)
    if number is None or not float(number).is_integer():
        return None
    return int(number)


def transform(rows: list[dict]) -> tuple[list[dict], int]:
    """Проверяет строки CSV и убирает повторы замеров одного кота за одну дату.

    Args:
        rows: Сырые строки из CSV.

    Returns:
        clean: Проверенные строки без повторов.
        rejected: Число отклонённых строк.
    """

    valid = []
    rejected = 0

    for row in rows:
        name = (row.get("name") or "").strip()
        breed = (row.get("breed") or "").strip() or "не указана"
        measured_at = parse_date(row.get("measured_at"))
        weight = parse_number(row.get("weight"), 0.5, 15)
        temperature = parse_number(row.get("temperature"), 36, 42)
        condition = parse_condition(row.get("condition_score"))

        if not name or measured_at is None or weight is None or temperature is None or condition is None:
            rejected += 1
            continue

        valid.append(
            {
                "name": name,
                "breed": breed,
                "measured_at": measured_at,
                "weight": round(weight, 2),
                "temperature": round(temperature, 2),
                "condition_score": condition,
            }
        )

    # Один и тот же кот не может быть взвешен дважды за день — оставляем последний замер.
    unique = {}
    for item in valid:
        unique[(item["name"].casefold(), item["measured_at"])] = item

    rejected += len(valid) - len(unique)
    return list(unique.values()), rejected


def load_weighings(db: Session, rows: list[dict], user_id: int) -> int:
    """Сохраняет замеры в базу и создаёт новых котов.

    Args:
        db: Сессия базы данных.
        rows: Проверенные строки.
        user_id: Кто запустил загрузку.

    Returns:
        imported: Число добавленных замеров.
    """

    cats = {cat.name.casefold(): cat for cat in db.scalars(select(Cats))}
    imported = 0

    for item in rows:
        key = item["name"].casefold()
        cat = cats.get(key)

        if cat is None:
            cat = Cats(
                name=item["name"],
                breed=item["breed"],
                status="на лечении",
                updated_by_id=user_id,
            )
            db.add(cat)
            db.flush()
            cats[key] = cat

        exists = db.scalar(
            select(Weighings).where(
                Weighings.cat_id == cat.id,
                Weighings.measured_at == item["measured_at"],
            )
        )
        if exists:
            continue

        db.add(
            Weighings(
                cat_id=cat.id,
                measured_at=item["measured_at"],
                weight=item["weight"],
                temperature=item["temperature"],
                condition_score=item["condition_score"],
            )
        )
        imported += 1

    db.commit()
    return imported


def create_run(db: Session, mode: str, path: str, user_id: int) -> EtlRun:
    """Создаёт запись о запуске загрузки.

    Args:
        db: Сессия базы данных.
        mode: Режим запуска.
        path: Имя файла-источника.
        user_id: Кто запустил загрузку.

    Returns:
        run: Новая запись о запуске.
    """

    run = EtlRun(source_filename=path, started_by_id=user_id, mode=mode)
    db.add(run)
    db.commit()
    return run


def fail_run(db: Session, run: EtlRun, error: Exception) -> None:
    """Отмечает запуск загрузки как упавший.

    Args:
        db: Сессия базы данных.
        run: Запись о запуске.
        error: Исключение, которое случилось.
    """

    db.rollback()
    run.error = str(error)
    run.status = "failed"
    run.finished_at = datetime.now()
    db.commit()


def finish_run(db: Session, run: EtlRun, extracted: int, rejected: int, imported: int) -> None:
    """Записывает итоги успешного запуска загрузки.

    Args:
        db: Сессия базы данных.
        run: Запись о запуске.
        extracted: Сколько строк прочитано.
        rejected: Сколько строк отклонено.
        imported: Сколько строк загружено.
    """

    run.finished_at = datetime.now()
    run.status = "finished"
    run.rows_extracted = extracted
    run.rows_rejected = rejected
    run.rows_imported = imported
    db.commit()


def run_etl(db: Session, path: Path, user_id: int) -> EtlRun:
    """Запускает полный цикл загрузки CSV.

    Args:
        db: Сессия базы данных.
        path: Путь к CSV-файлу.
        user_id: Кто запустил загрузку.

    Returns:
        run: Запись о запуске с итогами.
    """

    run = create_run(db, "etl", path.name, user_id)
    try:
        rows = extract_csv(path)
        clean, rejected = transform(rows)
        imported = load_weighings(db, clean, user_id)
        finish_run(db, run, len(rows), rejected, imported)
    except Exception as e:
        fail_run(db, run, e)
    return run


def list_sources() -> list[str]:
    """Возвращает список доступных CSV-файлов для загрузки.

    Returns:
        sources: Имена файлов и образец sample.
    """

    sources = ["sample"]
    if UPLOAD_DIR.exists():
        sources += sorted(p.name for p in UPLOAD_DIR.iterdir() if p.is_file())
    return sources


def resolve_source(name: str) -> Path:
    """Находит CSV-файл по имени, иначе берёт образец.

    Args:
        name: Имя выбранного файла.

    Returns:
        path: Путь к файлу.
    """

    if name:
        candidate = UPLOAD_DIR / Path(name).name
        if candidate.exists():
            return candidate
    return SAMPLE_CSV
