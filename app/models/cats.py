from typing import Optional

from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.users import Users


class Cats(Base):
    """Модель таблицы котов."""

    __tablename__ = "cats"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    breed: Mapped[str] = mapped_column(String(100), default="не указана")
    # Статус пациента: "на лечении" или "дома".
    status: Mapped[str] = mapped_column(String(20), default="на лечении")

    updated_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    updated_by: Mapped[Optional[Users]] = relationship()

    weighings: Mapped[list["Weighings"]] = relationship(
        back_populates="cat",
        cascade="all, delete-orphan",
        order_by="Weighings.measured_at",
    )
