from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.books import BookModel

class GenreModel(Base):
    __tablename__ = "genres"

    id: Mapped[int] = mapped_column(primary_key=True) # id жанра
    title: Mapped[str] = mapped_column(unique=True)   # Название жанра

    # Технические поля. Для отладки
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    # У жанра может быть множество книг (list)
    # Обращение к genre.books вернет список книг, поэтому list[]
    books: Mapped[list[BookModel]] = relationship(back_populates="genre")

    def __repr__(self) -> str:
        return (
            # Применяется неявная конкатенация строк
            "<GenreModel: "
            f"id={self.id}, "
            f"title={self.title!r}, "
            f"created_at={self.created_at!r}, "
            f"updated_at={self.updated_at!r}"
            ">"
        )