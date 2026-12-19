from datetime import date

from sqlalchemy import Date, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.cats import Cats


class Weighings(Base):
    """Модель таблицы замеров котов."""

    __tablename__ = "weighings"

    id: Mapped[int] = mapped_column(primary_key=True)
    cat_id: Mapped[int] = mapped_column(
        ForeignKey("cats.id", ondelete="CASCADE"),
        index=True,
    )
    measured_at: Mapped[date] = mapped_column(Date)
    weight: Mapped[float] = mapped_column(Float)
    temperature: Mapped[float] = mapped_column(Float)
    condition_score: Mapped[int] = mapped_column(Integer)

    cat: Mapped[Cats] = relationship(back_populates="weighings")
