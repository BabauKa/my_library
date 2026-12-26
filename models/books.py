from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base

if TYPE_CHECKING:
    from models.genres import GenreModel

# Объяснение про:
# from __future__ import annotations
# if TYPE_CHECKING:
#    from models.genres import GenreModel
#
# Проблема циклического импорта: для правильной аннотации типа нужно сделать перекрестный импорт,
# чтобы каждая из моделей узнали о существование друг друга. Однако, ни один из файлов не может
# до конца загрузиться раньше другого -> ImportError

# Для IDE, линтера, статического анализатора создается подсказка, чтобы они заглянули в соседний файл
# через TYPE_CHECKING для автодоплнения и проверки типов. При этом КОД НЕ ВЫПОЛНЯЕТСЯ ПРИ ЗАПУСКЕ

# Для интерпретатора прописывается from __future__ import annotations, что откладывает вычисление типов,
# превращая их в обычные строки, чтобы Python не упал с ошибкой -> NameError

# SQLAlchemy, когда все файлы загружены, берет строковые имена, находит соответствутющие классы в общем реесте
# и настраивает связи между таблицами (relationships)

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

    # Для связи таблиц указывается внешний ключ таблица.связь (genres.id) (Связь внутри SQL-таблиц)
    # Внешний ключ в БД называется ограничением, потому что не просто соединяет таблицы,
    # а жестко ограничивает запись несуществующих или несогласованных данных
    # Поэтому при пересборке таблицы SQLite без параметра name=, дает ему None,
    # А Alembic требует, чтобы у каждого ограничения было имя
    genre_id: Mapped[int | None] = mapped_column(ForeignKey("genres.id", name="fk_books_genre_id_genres", ondelete="SET NULL"))
    # У книги может быть только один жанр - поэтому GenreModel без list (Или его вовсе нет None)
    # Поле genre вернет либо один объект GenreModel, либо None
    # (Связь внутри ORM)
    genre: Mapped[GenreModel | None] = relationship(back_populates="books")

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
            f"genre_id={self.genre_id}, "
            f"created_at={self.created_at!r}, "
            f"updated_at={self.updated_at!r}"
            ">"
        )