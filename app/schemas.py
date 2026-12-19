from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CatStatus = Literal["на лечении", "дома"]


class CatsIn(BaseModel):
    """Схема входных данных для создания кота."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    breed: str = Field(default="не указана", max_length=100)
    status: CatStatus = "на лечении"


class CatsOut(BaseModel):
    """Схема ответа с данными кота."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    breed: str
    status: str
