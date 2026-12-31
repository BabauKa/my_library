from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError

from crud.books import (
    COLUMN_FIELD,
    create_book,
    delete_book,
    get_book_by_id,
    get_books,
    update_book,
)
from crud.genres import get_genre_by_id
from database import SessionDep
from schemas.books import BookAddSchema, BookOutSchema, BookUpdateSchema
from utils import book_to_csv, csv_to_book

book_router = APIRouter(
    prefix="/books",
    tags=["Книги"]
)

# NOTE: Если при наведение указан тип возвращаемого значения CoroutineType[Any, Any, Sequence[BookModel]]
# То в таком случае нужно ставить await для распаковки корутины

@book_router.post("", status_code=status.HTTP_201_CREATED)
async def add_book(
    session: SessionDep,
    book_data: BookAddSchema,
) -> BookOutSchema:
    """Эндпоинт для добавления новой книги в базу данных

    Args:
        session (SessionDep): Активная асинхронная сессия
        book_data (BookAddSchema): Данные в формате JSON соответствующие Pydantic-схеме BookAddSchema

    Raises:
        HTTPException: Книга с таким названием и автором уже существует в БД - статус-код 409 CONFLICT

    Returns:
        BookOutSchema: Данные в формате JSON соответствующие Pydantic-схеме BookOutSchema
    """
    # Проверка существует ли такой жанр в базе данных
    if book_data.genre_id is not None:
        genre = await get_genre_by_id(session, book_data.genre_id)
        if genre is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Жанр с таким id {book_data.genre_id!r} не найден",
            )

    # Если при добавлении книги обнаружится, что нарушена уникальность
    # SQLAlchemy выбросит исключение IntegrityError
    try:
        new_book = await create_book(session, book_data)
    except IntegrityError as err:
        # "from err" явно связывает исходную ошибку БД с HTTPException,
        # сохраняя первопричину в логах вместо сообщения о случайном сбое при обработке
        # "from None" нужен для того, чтобы скрыть намеренно чувствительные данные
        # Например, SQL-запрос с паролем
        # Изначально исклюение IntegrityError, потом поднимается HTTPException
        # И явно уточняется, что одна ошибка перетекла в другую (не случайный сбой)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Книга {book_data.title!r} автора {book_data.author!r} уже добавлена в библиотеку",
        ) from err

    return BookOutSchema.model_validate(new_book)

@book_router.get("", status_code=status.HTTP_200_OK)
async def get_all_books(
    session: SessionDep,
    title: str | None = None,
    limit: int | None = None,
    offset: int | None = None,
    is_read: bool | None = None,
    genre_id: int | None = None,
    order_by: COLUMN_FIELD = "id",
) -> list[BookOutSchema]:
    """Эндпоинт получает список всех книг с опциональной фильтрацией по названию и лимитом

    Args:
        session (SessionDep): Активная асинхронная сессия
        title (str | None, optional): Подстрока для поиска по названию книги. По умолчанию `None`
        limit (int | None, optional): Ограничение по количеству возвращаемых книг. По умолчанию `None`
        offset (int | None, optional): Пропуск указанного количества строк. По умолчанию `None`
        is_read (bool | None, optional): Фильтр по статусу прочтения. По умолчанию `None`
        genre_id (int | None, optional): Идентификационный номер жанра. По умолчанию `None`
        order_by (COLUMN_FIELD, optional):Сортировка по колонкам модели. По умолчанию "id"

    Returns:
        list[BookOutSchema]: Список Pydantic-схем книг для передачи клиенту в формате JSON
    """
    all_books = await get_books(
        session,
        title=title,
        limit=limit,
        offset=offset,
        is_read=is_read,
        genre_id=genre_id,
        order_by=order_by,
    )
    
    return [BookOutSchema.model_validate(book) for book in all_books]

# Эндпоинт ставится выше /{book_id}, иначе FastAPI примет "export" за {book_id}
# и выдаст ошибку, попытавшись привести "export" к типу int
@book_router.get("/export", status_code=status.HTTP_200_OK)
async def export_book_data(session: SessionDep) -> StreamingResponse:
    """Эндпоинт получает список всех книг, формирует csv-файл и отправляет его клиенту

    Args:
        session (SessionDep): Активная асинхронная сессия

    Returns:
        StreamingResponse: Потоковый HTTP-ответ с CSV-файлом для скачивания
    """
    # Получение всех книг
    all_books = await get_books(session)

    # Запись книг в csv-файл
    csv_data = book_to_csv(all_books)

    return StreamingResponse(
        content=csv_data, # Что отдаем
        media_type="text/csv", # В каком формате
        headers={ # Указание браузеру: это файл с названием my_library.csv, который нужно сохранить, а не показать
            "Content-Disposition": 'attachment; filename="my_library.csv"'
        },
    )

@book_router.post("/import", status_code=status.HTTP_202_ACCEPTED)
async def import_book_data(
    file: UploadFile,
    background_tasks: BackgroundTasks,
) -> dict[str, str]:
    """Эндпоинт получает файл, читает и отдает фоновой задачи на импортирование данных в базу данных

    Args:
        file (UploadFile): Файл для импортирования в базу данных
        background_tasks (BackgroundTasks): Фоновая задача для обработки файла

    Raises:
        HTTPException: Передан пустой файл или не файл csv формата - статус-код 400 BAD REQUEST

    Returns:
        dict[str, str]: Сообщение, что файл принят в работу
    """
    # Если имя файла не None или не заканчивается на .csv - ошибка, статус-код 400
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Требуется формат файла .csv",
        )

    # Чтение файла и получение сырых байтов
    file_data = await file.read()
    # Декодирование. Перевод в строку
    try:
        csv_text = file_data.decode("utf-8-sig")
    except UnicodeDecodeError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Файл должен быть в кодировке UTF-8",
        ) from err

    # Добавление в фоновую задачу
    background_tasks.add_task(csv_to_book, csv_text)
    return {"status": "Файл принят в обработку"}

@book_router.get("/{book_id}", status_code=status.HTTP_200_OK)
async def get_book(
    session: SessionDep,
    book_id: int,
) -> BookOutSchema:
    """Эндпоинт получает конкретную книгу по ее id в БД

    Args:
        session (SessionDep): Активная асинхронная сессия
        book_id (int): Идентификационный номер книги

    Raises:
        HTTPException: Книга с таким id не найдена в базе данных - статус-код 404 NOT FOUND

    Returns:
        BookOutSchema: Данные в формате JSON соответствующие Pydantic-схеме BookOutSchema
    """
    book = await get_book_by_id(session, book_id)

    if book is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Книга с таким id {book_id!r} не найдена",
        )
    
    return BookOutSchema.model_validate(book)

@book_router.put("/{book_id}", status_code=status.HTTP_200_OK)
async def complete_update_book(
    session: SessionDep,
    book_data: BookAddSchema, # Для PUT-метода используется Pydantic-схема cо всеми обязательными полями
    book_id: int,
) -> BookOutSchema:
    """Эндпоинт полностью изменяет данные книги через входящую в нее Pydantic-схему

    Args:
        session (SessionDep): Активная асинхронная сессия
        book_data (BookAddSchema): Данные в формате JSON соответствующие Pydantic-схеме BookAddSchema
        book_id (int): Идентификационный номер книги

    Raises:
        HTTPException: Книга с таким id не найдена в базе данных - статус-код 404 NOT FOUND

    Returns:
        BookOutSchema: Данные в формате JSON соответствующие Pydantic-схеме BookOutSchema
    """
    # Проверка существует ли такой жанр в базе данных
    if book_data.genre_id is not None:
        genre = await get_genre_by_id(session, book_data.genre_id)
        if genre is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Жанр с таким id {book_data.genre_id!r} не найден",
            )

    try:
        new_book_data = await update_book(session, book_id, book_data)
    except IntegrityError as err:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Книга {book_data.title!r} автора {book_data.author!r} уже добавлена в библиотеку",
        ) from err

    if new_book_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Книга с таким id {book_id!r} не найдена",
        )

    return BookOutSchema.model_validate(new_book_data)

@book_router.patch("/{book_id}", status_code=status.HTTP_200_OK)
async def partial_update_book(
    session: SessionDep,
    book_data: BookUpdateSchema,
    book_id: int,
) -> BookOutSchema:
    """Эндпоинт частично изменяет данные книги через входящую в нее Pydantic-схему

    Args:
        session (SessionDep): Активная асинхронная сесия
        book_data (BookUpdateSchema): Данные в формате JSON соответствующие Pydantic-схеме BookUpdateSchema
        book_id (int): Идентификационный номер книги

    Raises:
        HTTPException: Книга с таким id не найдена в базе данных - статус-код 404 NOT FOUND

    Returns:
        BookOutSchema: Данные в формате JSON соответствующие Pydantic-схеме BookOutSchema
    """
    # Проверка существует ли такой жанр в базе данных
    if book_data.genre_id is not None:
        genre = await get_genre_by_id(session, book_data.genre_id)
        if genre is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Жанр с таким id {book_data.genre_id!r} не найден",
            )

    try:
        new_book_data = await update_book(session, book_id, book_data)
    except IntegrityError as err:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Книга с таким названием и автором уже существует в библиотеке",
        ) from err
    
    if new_book_data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Книга с таким id {book_id!r} не найдена",
        )

    return BookOutSchema.model_validate(new_book_data)

# По стандарту статус-код 204 не может иметь тела
# Возвращать ничего не нужно!
@book_router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book_by_id(
    session: SessionDep,
    book_id: int,
) -> None:
    """Эндпоинт удаляет данные книги из базы данных по ее id

    Args:
        session (SessionDep): Активная асинхронная сессия
        book_id (int): Идентификационный номер книги

    Raises:
        HTTPException: Книга с таким id не найдена в базе данных - статус-код 404 NOT FOUND
    """
    is_deleted = await delete_book(session, book_id)
    
    if is_deleted is False:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Книга с таким id {book_id!r} не найдена",
        )