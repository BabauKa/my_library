from datetime import UTC, datetime

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# Базовый класс, от которого наследуются остальные модели
class Base(DeclarativeBase):
    pass

# Модель таблицы книги
class BookModel(Base):
    __tablename__ = "books"
    __table_args__ = (
        # name= нужен для Alembic, чтобы была правильная миграция и откат
        # Иначе могут возникнуть в дальнейшем проблемы проблемы
        # Еще один плюс - откладка и логирование
        UniqueConstraint("title", "author", name="uq_book_title_author"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)       # id - создается базой данных
    title: Mapped[str]                                      # Название книги
    author: Mapped[str]                                     # Автор книги
    year: Mapped[int]                                       # Год издания
    pages: Mapped[int]                                      # Количество страниц
    is_read: Mapped[bool] = mapped_column(default=False)    # Статус прочитан или нет

    # Технические поля. Для отладки
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(UTC), # lambda генерирует время в момент обращения к БД
        onupdate=lambda: datetime.now(UTC), # UTC - привязывает к часовому поясу, а не к локальному времени
    )

    # Техническое (строковое) представление для отладки
    # Из-за отсутствия __str__, Python сам подставит __repr__: str(экземпляр)
    def __repr__(self) -> str:
        return (
            # Применяется неявная конкатенация строк
            "<BookModel: "
            f"id={self.id}, "
            f"title={self.title!r}, "
            f"author={self.author!r}, "
            f"year={self.year}, "
            f"pages={self.pages}, "
            f"is_read={self.is_read}, "
            f"created_at={self.created_at!r}, "
            f"updated_at={self.updated_at!r}"
            ">"
        )