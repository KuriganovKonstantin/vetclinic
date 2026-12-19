from fastapi import Request, Depends, HTTPException

from app.auth import get_current_user
from app.models.users import Users

ROLE_LEVELS = {"user": 1, "moderator": 2, "admin": 3}


def require_user(user: Users | None = Depends(get_current_user)) -> Users:
    """Пускает только авторизованных пользователей.

    Args:
        user: Текущий пользователь из сессии.

    Returns:
        user: Авторизованный пользователь.
    """

    if user is None:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return user


def require_role(min_role: str):
    """Создаёт зависимость, которая проверяет роль пользователя.

    Args:
        min_role: Минимальная нужная роль.

    Returns:
        checker: Функция-проверка роли для Depends.
    """

    def checker(user: Users = Depends(require_user)) -> Users:
        """Проверяет, что роль пользователя не ниже нужной.

        Args:
            user: Авторизованный пользователь.

        Returns:
            user: Пользователь с достаточной ролью.
        """

        if ROLE_LEVELS[user.role] < ROLE_LEVELS[min_role]:
            raise HTTPException(
                status_code=403,
                detail={
                    "message": f"Forbidden. Require {min_role} role",
                    "needed_role": min_role,
                }
            )
        return user

    return checker
