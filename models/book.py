from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# Базовый класс, от которого наследуются остальные модели
class Base(DeclarativeBase):
    pass

# Модель таблицы книги
class BookModel(Base):
    __tablename__ = "books"

    id: Mapped[int] = mapped_column(primary_key=True)       # id - создается базой данных
    title: Mapped[str]                                      # Название книги
    author: Mapped[str]                                     # Автор книги
    year: Mapped[int]                                       # Год издания
    pages: Mapped[int]                                      # Количество страниц
    is_read: Mapped[bool] = mapped_column(default=False)    # Статус прочитан или нет