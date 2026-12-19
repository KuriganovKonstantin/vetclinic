import pytest
from pydantic import ValidationError

from app.schemas import CatsIn


def test_cat_create_strips_name(cat_payload) -> None:
    """Проверяет, что схема убирает пробелы в кличке."""

    cat_payload["name"] = "   Барсик    "

    cat = CatsIn(**cat_payload)

    assert cat.name == "Барсик"
    assert cat.status == "на лечении"


@pytest.mark.parametrize(
    "payload_part",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "я" * 101},
        {"status": "усыновлён"},
        {"breed": "п" * 101},
    ],
)
def test_cat_create_rejects_invalid_data(cat_payload, payload_part) -> None:
    """Проверяет, что схема отклоняет неверные данные.

    Args:
        cat_payload: Базовые данные кота.
        payload_part: Испорченное поле.
    """

    payload = {**cat_payload, **payload_part}

    with pytest.raises(ValidationError):
        CatsIn(**payload)
