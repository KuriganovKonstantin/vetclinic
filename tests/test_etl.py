from datetime import date

from app import etl


def test_resolve_source_uses_upload_or_sample(tmp_path, monkeypatch) -> None:
    """Проверяет выбор файла: загруженный или образец.

    Args:
        tmp_path: Временная папка теста.
        monkeypatch: Подмена путей в модуле etl.
    """

    uploads = tmp_path / "uploads"
    uploads.mkdir()
    uploaded_file = uploads / "sources.csv"
    uploaded_file.write_text("name,breed,measured_at,weight,temperature,condition_score\n", encoding="utf-8")

    sample_file = tmp_path / "sample.csv"
    sample_file.write_text("name,breed,measured_at,weight,temperature,condition_score\n", encoding="utf-8")

    monkeypatch.setattr(etl, "UPLOAD_DIR", uploads)
    monkeypatch.setattr(etl, "SAMPLE_CSV", sample_file)

    assert etl.resolve_source("sources.csv") == uploaded_file
    assert etl.resolve_source("some_wrong.csv") == sample_file


def test_transform_rejects_bad_rows_and_duplicates() -> None:
    """Проверяет, что transform отбрасывает плохие строки и повторы."""

    rows = [
        {"name": "Барсик", "breed": "метис", "measured_at": "2026-11-10",
         "weight": "4.8", "temperature": "38.4", "condition_score": "6"},
        # повторный замер того же кота за ту же дату — отбрасывается
        {"name": "барсик", "breed": "метис", "measured_at": "2026-11-10",
         "weight": "4.9", "temperature": "38.5", "condition_score": "6"},
        # некорректные значения
        {"name": "Мурка", "breed": "британская", "measured_at": "2026-11-11",
         "weight": "abc", "temperature": "38.2", "condition_score": "7"},
        {"name": "Мурка", "breed": "британская", "measured_at": "2026-11-11",
         "weight": "4.2", "temperature": "45", "condition_score": "7"},
        {"name": "Мурка", "breed": "британская", "measured_at": "2026-11-11",
         "weight": "4.2", "temperature": "38.2", "condition_score": "12"},
        {"name": "", "breed": "метис", "measured_at": "2026-11-11",
         "weight": "4.2", "temperature": "38.2", "condition_score": "6"},
    ]

    clean, rejected = etl.transform(rows)

    assert rejected == 5
    assert len(clean) == 1
    # из двух повторов остаётся последний, поэтому и кличка в нижнем регистре
    assert clean[0]["name"] == "барсик"
    assert clean[0]["measured_at"] == date(2026, 11, 10)
    assert clean[0]["weight"] == 4.9
    assert clean[0]["condition_score"] == 6
