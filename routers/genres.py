from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError

from crud.genres import (
    create_genre,
    delete_genre,
    get_all_genres,
    get_genre_by_id,
    get_genre_by_title,
)
from database import SessionDep
from schemas.genres import GenreAddSchema, GenreOutSchema

genre_router = APIRouter(
    prefix="/genres",
    tags=["Жанры"],
)

@genre_router.post("", status_code=status.HTTP_201_CREATED)
async def add_genre(session: SessionDep, genre_data: GenreAddSchema) -> GenreOutSchema:
    """Эндпоинт добавляет новый жанр в базу данных

    Args:
        session (SessionDep): Активная асинхронная сессия
        genre_data (GenreAddSchema): Данные в формате JSON соответствующие Pydantic-схеме GenreAddSchema

    Raises:
        HTTPException: Жанр с таким названием существует в базе данных - статус-код 409 CONFLICT

    Returns:
        GenreOutSchema: Данные в формате JSON соответствующие Pydantic-схеме GenreOutSchema
    """    
    try:
        new_genre = await create_genre(session, genre_data)
    except IntegrityError as err:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Данный жанр {genre_data.title} уже добавлен в библиотеку"
        ) from err

    return GenreOutSchema.model_validate(new_genre)

@genre_router.get("", status_code=status.HTTP_200_OK)
async def get_genres(session: SessionDep, title: str | None = None) -> list[GenreOutSchema]:
    """Эндпоинт получает список всех жанров или конкретного, если передан параметр `title=`

    Args:
        session (SessionDep): Активная асинхронная сессия
        title (str | None, optional): Наименование жанра. По умолчанию `None`

    Returns:
        list[GenreOutSchema]: Список Pydantic-схем жанров для передачи клиенту в формате JSON
    """
    # Если название жанра передано -> отдается один жанр
    if title is not None:
        # Приведение к нижнему регистру, так как в базе хранится именно в таком формате
        genre = await get_genre_by_title(session, title.strip().lower())
        
        return [GenreOutSchema.model_validate(genre)] if genre else []

    # Название жанра не передано -> отдаются все элементы целиком
    all_genres = await get_all_genres(session)

    return [GenreOutSchema.model_validate(genre) for genre in all_genres]

@genre_router.get("/{genre_id}", status_code=status.HTTP_200_OK)
async def get_genre(session: SessionDep, genre_id: int) -> GenreOutSchema:
    """Эндпоинт получает конкретный жанр по его id в базу данных

    Args:
        session (SessionDep): Активная асинхронная сессия
        genre_id (int): Идентификационный номер жанра

    Raises:
        HTTPException: Жанр с таким id не найден в базе данных - статус-код 404 NOT FOUND

    Returns:
        GenreOutSchema: Данные в формате JSON соответствующие Pydantic-схеме GenreOutSchema
    """
    genre = await get_genre_by_id(session, genre_id)

    if genre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Жанр с таким ID {genre_id} не найден",
        )

    return GenreOutSchema.model_validate(genre)

@genre_router.delete("/{genre_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_genre_by_id(session: SessionDep, genre_id: int) -> None:
    """Эндпоинт удаляет данные жанра из базы данных по его id

    Args:
        session (SessionDep): Активная асинхронная сессия
        genre_id (int): Идентификационный номер жанра

    Raises:
        HTTPException: Жанр с таким id не найден в базе данных - статус-код 404 NOT FOUND
    """    
    is_deleted = await delete_genre(session, genre_id)

    if is_deleted is False:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Жанр с таким id {genre_id!r} не найден",
        )