from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.books import BookModel
from schemas.books import BookAddSchema, BookUpdateSchema


async def create_book(session: AsyncSession, book_data: BookAddSchema) -> BookModel:
    """Функция создание книги с заполнением информацией о ней в базу данных

    Args:
        session (AsyncSession): Активная асинхронная сессия
        book_data (BookAddSchema): Данные, соответствующие схеме BookAddSchema

    Returns:
        BookModel: Объект ORM модели BookModel
    """
    # Из Pydantic схемы в словарь
    book_dict = book_data.model_dump()

    # Распаковка словаря в модель BookModel
    new_book = BookModel(**book_dict)

    # Добавление в очередь на транзакцию
    session.add(new_book)
    # Промежуточная фиксация
    await session.flush()

    # Возврат объекта ORM модели BookModel
    return new_book

async def update_book(
    session: AsyncSession, 
    book_id: int, 
    book_data: BookAddSchema | BookUpdateSchema, # BookAddSchema для PUT-метода | BookUpdateSchema для PATCH-метода
) -> BookModel | None:
    """Функция обновляет данные в зависимости от вызываемого метода PUT | PATCH

    Args:
        session (AsyncSession): Активная асинхронная сессия
        book_id (int): Идентификационный номер книги
        book_data (BookAddSchema | BookUpdateSchema): Схема BookAddSchema для PUT-метода, схема BookUpdateSchema для PATCH метода

    Returns:
        BookModel | None: Объект ORM модели BookModel или ничего, если книги по такому id нет
    """
    # Быстрый поиск книги модели BookModel по ее id
    result = await session.get(BookModel, book_id)
    # Результат None? Вернуть None
    if result is None:
        return None

    # exclude_unset=True - берет только те поля, которые явно переданы
    # exclude_none=True - Поля с None (null) не попадут в update_dict
    update_dict = book_data.model_dump(exclude_unset=True, exclude_none=True)

    # Объект, имя атрибута, новое значение
    # Абсолютно одно и тоже
    # setattr(result, "is_read", True)
    # result.is_read = True
    for key, value in update_dict.items():
        setattr(result, key, value)

    await session.flush()

    return result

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
        limit (int | None): Ограничение на вывод количества книг. По умолчанию `None`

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

async def get_books(session: AsyncSession, limit: int | None = None) -> Sequence[BookModel]:
    """Функция возвращает все книги или ограниченное количество при установленной аргументе `limit`

    Args:
        session (AsyncSession): Активная асинхронная сессия
        limit (int | None, optional): Ограничение на вывод количества книг. По умолчанию `None`

    Returns:
        Sequence[BookModel]: Коллекция объектов BookModel
    """
    stmt = select(BookModel)

    if limit:
        stmt = stmt.limit(limit)

    # Точка .all имеет более высокий приоритет, чем await
    # Выражение разбито на две части
    result = await session.scalars(stmt)

    return result.all()

async def delete_book(session: AsyncSession, book_id: int) -> bool:
    """Функция удаляет книгу по id

    Args:
        session (AsyncSession): Активная асинхронная сессия
        book_id (int): Идентификационный номер книги

    Returns:
        bool: Подтверждение была ли книга действительна удалена (True) или ее не было в БД (False)
    """
    stmt = (
        delete(BookModel)
        .where(BookModel.id == book_id)
        .returning(BookModel.id) # Возвращает id удаленного объекта или None
    )
    
    # scalar предназначен только для запросов
    # delete выполняется через execute
    # При добавлении returning() возвращаются данные, поэтому scalar можно использовать

    # Если книга с id=5 была в базе: SQLite удаляет строку и возвращает число 5
    # Если книги с id=5 не было: SQLite вникого не удаляет и возвращает пустоту - запишется None
    result = await session.scalar(stmt)
    await session.flush()

    # 5 is not None -> True
    # None is not None -> False
    return result is not None