from sqlalchemy import select

from app.auth import hash_password
from app.models.cats import Cats
from app.models.users import Users


def test_list_cats_requires_login(client) -> None:
    """Проверяет, что список котов закрыт для гостя."""

    response = client.get("/cats", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"


def test_create_cat_saves_data(admin_client, db_session, cat_payload) -> None:
    """Проверяет, что админ создаёт кота через API."""

    response = admin_client.post("/api/cats", json=cat_payload)

    assert response.status_code == 201
    body = response.json()
    assert body == {"id": body["id"], **cat_payload}

    saved_cat = db_session.get(Cats, body["id"])
    assert saved_cat is not None


def test_register_page_opens(client) -> None:
    """Проверяет, что страница регистрации открывается."""

    response = client.get("/register")

    assert response.status_code == 200
    assert "Регистрация" in response.text


def test_register_creates_user_with_user_role(client, db_session) -> None:
    """Проверяет регистрацию нового пользователя с ролью user."""

    response = client.post(
        "/api/register",
        data={"username": "newbie", "password": "secret1"},
        follow_redirects=False,
    )

    assert response.status_code == 302
    assert response.headers["Location"] == "/cats?msg=registered"
    assert "session_id" in response.cookies

    user = db_session.scalar(select(Users).where(Users.username == "newbie"))
    assert user is not None
    assert user.role == "user"
    assert user.password == hash_password("secret1")

    # После регистрации пользователь сразу авторизован.
    assert client.get("/cats").status_code == 200


def test_register_rejects_busy_login(client, db_session) -> None:
    """Проверяет отказ при занятом логине."""

    db_session.add(Users(username="taken", password="x", role="user"))
    db_session.commit()

    response = client.post(
        "/api/register",
        data={"username": "taken", "password": "secret1"},
    )

    assert response.status_code == 400
    assert "занят" in response.text


def test_register_rejects_short_password(client, db_session) -> None:
    """Проверяет отказ при коротком пароле."""

    response = client.post(
        "/api/register",
        data={"username": "newbie", "password": "123"},
    )

    assert response.status_code == 400
    assert "Пароль" in response.text
    assert db_session.scalar(select(Users).where(Users.username == "newbie")) is None


def test_register_rejects_password_of_spaces(client, db_session) -> None:
    """Проверяет отказ при пароле из одних пробелов."""

    response = client.post(
        "/api/register",
        data={"username": "newbie", "password": "      "},
    )

    assert response.status_code == 400
    assert db_session.scalar(select(Users).where(Users.username == "newbie")) is None


def test_register_rejects_busy_login_in_other_case(client, db_session) -> None:
    """Проверяет отказ при занятом логине в другом регистре."""

    db_session.add(Users(username="taken", password="x", role="user"))
    db_session.commit()

    response = client.post(
        "/api/register",
        data={"username": "Taken", "password": "secret1"},
    )

    assert response.status_code == 400
    assert "занят" in response.text


def test_delete_cat_removes_it(admin_client, db_session, cat_payload) -> None:
    """Проверяет, что админ удаляет карточку кота."""

    saved = Cats(name="Рыжик", breed="метис", status="дома")
    db_session.add(saved)
    db_session.commit()

    response = admin_client.post(f"/cats/{saved.id}/delete", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"] == "/cats?msg=deleted"
    assert db_session.get(Cats, saved.id) is None
