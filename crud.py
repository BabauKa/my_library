from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.book import BookModel


async def get_book_by_id(session: AsyncSession, book_id: int) -> BookModel | None:
    """Функция поиска книги по id

    Args:
        session (AsyncSession): Активная асинхронная сессия
        book_id (int): Идентификационный номер книги

    Returns:
        BookModel | None: Вернет объект модели BookModel или None, если результат не был найден
    """
    # Быстрый поиск книги модели BookModel по ее id
    result = await session.get(BookModel, book_id)
    
    return result

async def get_book_by_title(session: AsyncSession, title: str, limit: int | None = None) -> Sequence[BookModel]:
    """Поиск книг по названию содержающую строчку/название `title`

    Args:
        session (AsyncSession): Активная асинхронная сессия
        title (str): Название книги
        limit (int | None): Ограничение на вывод количества книг

    Returns:
        Sequence[BookModel]: Коллекция объектов BookModel
    """
    # Поиск по подстрочке, которая содержит title
    # Могут быть проблемы с кириллицей
    # TODO: Унифицировать title к единому виду - lowercase
    stmt = select(BookModel).where(BookModel.title.ilike(f"%{title}%"))

    # Если лимит указан - добавить к запросу
    if limit:
        stmt = stmt.limit(limit)

    result = await session.scalars(stmt)
    return result.all()

async def get_books(session: AsyncSession) -> Sequence[BookModel]:
    """Функция получения всех доступных книг

    Args:
        session (AsyncSession): Активная асинхронная сессия

    Returns:
        Sequence[BookModel]: Коллекция объектов BookModel
    """
    # Точка .all имеет более высокий приоритет, чем await
    # Выражение разбито на два выражения
    result = await session.scalars(select(BookModel))
    return result.all()