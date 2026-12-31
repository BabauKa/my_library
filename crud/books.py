from collections.abc import Sequence
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.books import BookModel
from schemas.books import BookAddSchema, BookUpdateSchema

# Разрешенные 
COLUMN_FIELD = Literal["id", "title", "author", "year", "pages", "created_at"]
ORDER_BY_COLUMN = {
    "id": BookModel.id,
    "title": BookModel.title,
    "author": BookModel.author,
    "year": BookModel.year,
    "pages": BookModel.pages,
    "created_at": BookModel.created_at,
}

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
    # Обновление делается, чтобы подтянуть модель жанров, если у книги
    # она присутствует
    await session.refresh(new_book, attribute_names=["genre"])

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
    await session.refresh(result, attribute_names=["genre"])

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
    # Загрузка поля genre через selectinload, чтобы SQLAlchemy не делал тихие запросы в БД,
    # иначе при асинхронном коде может упасть ошибка
    result = await session.get(
        BookModel,
        book_id,
        options=[selectinload(BookModel.genre)],
    )

    return result

async def get_books(
    session: AsyncSession,
    *, # keyword-only. Нужно указывать необязательные параметры явно по имени
    title: str | None = None,
    limit: int | None = None,
    offset: int | None = None,
    is_read: bool | None = None,
    genre_id: int | None = None,
    order_by: COLUMN_FIELD = "id",
) -> Sequence[BookModel]:
    """Функция возвращает все книги с возможностью фильтрации и пагинации

    Args:
        session (AsyncSession): Активная асинхронная сессия
        title (str | None, optional): Название книги. По умолчанию `None`
        limit (int | None, optional): Ограничение на вывод количества книг. По умолчанию `None`
        offset (int | None, optional): Пропуск указанного количества строк. По умолчанию `None`
        is_read (bool | None, optional): Фильтр по статусу прочтения. По умолчанию `None`
        genre_id (int | None, optional): Идентификационный номер жанра. По умолчанию `None`
        order_by (COLUMN_FIELD, optional): Сортировка по колонкам модели. По умолчанию "id"

    Returns:
        Sequence[BookModel]: Коллекция объектов BookModel
    """
    stmt = select(BookModel).options(selectinload(BookModel.genre))

    # Поиск по подстрочке, которая содержит title
    # Могут быть проблемы с кириллицей
    if title is not None:
        stmt = stmt.where(BookModel.title.ilike(f"%{title.strip()}%"))

    # Сработает два сценария, вместо трех, если была указана инструкция: if is_read
    # is_read = True -> WHERE is_read = True
    # is_read = False -> WHERE is_read = False
    if is_read is not None:
        # Эквивалентно BookModel.is_read == is_read
        stmt = stmt.where(BookModel.is_read.is_(is_read))

    # Фильтр по жанрам
    if genre_id is not None:
        stmt = stmt.where(BookModel.genre_id == genre_id)

    # Сортировка
    # SQLite не гарантирует сортировку по порядку, особенно по id
    # Поэтому БД нужно явно указать сортировку
    column = ORDER_BY_COLUMN.get(order_by, BookModel.id)
    stmt = stmt.order_by(column)

    # offset - это пропуск указанного количества строк
    # Например, для получения строк с 21 по 30 (пропустить первые 20)
    # нужно задать значение offset(20)
    if offset is not None:
        stmt = stmt.offset(offset)

    if limit is not None:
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