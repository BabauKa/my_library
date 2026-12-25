from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.genres import GenreModel
from schemas.genres import GenreAddSchema


async def create_genre(session: AsyncSession, genre_data: GenreAddSchema) -> GenreModel:
    """Функция создания жанра с заполнением информации о нем и внесение в базу данных

    Args:
        session (AsyncSession): Активная асинхронная сессия
        genre_data (GenreAddSchema): Данные, соответствующие схеме GenreAddSchema

    Returns:
        GenreModel: Объект ORM модели GenreModel
    """
    genre_dict = genre_data.model_dump()
    new_genre = GenreModel(**genre_dict)

    session.add(new_genre)
    await session.flush()

    return new_genre

async def get_genre_by_id(session: AsyncSession, genre_id: int) -> GenreModel | None:
    """Функция поиска жанра по id

    Args:
        session (AsyncSession): Активная асинхронная сессия
        genre_id (int): Идентификационный номер жанра

    Returns:
        GenreModel | None: Вернет объект модели GenreModel или None, если результат не был найден
    """
    result = await session.get(GenreModel, genre_id)

    return result

async def get_genre_by_title(session: AsyncSession, title: str) -> GenreModel | None:
    """Функция поиска жанра по его точному наименованию жанра

    Args:
        session (AsyncSession): Активная асинхронная сессия
        title (str): Наименование жанра

    Returns:
        GenreModel | None: Вернет объект модели GenreModel или None, если результат не был найден
    """
    # В случае с жанром требуется именно точное совпадение, чем у книг
    # поиск по подстроке не подходит
    stmt = select(GenreModel).where(GenreModel.title == title)

    result = await session.scalar(stmt)
    return result

async def get_all_genres(session: AsyncSession) -> Sequence[GenreModel]:
    """Функция полученя всех доступных жанров в базе данных

    Args:
        session (AsyncSession): Активная асинхронная сессия

    Returns:
        Sequence[GenreModel]: Коллекция объектов GenreModel
    """
    # Сортировка по наименованию жанра
    stmt = select(GenreModel).order_by(GenreModel.title)
    
    result = await session.scalars(stmt)

    return result.all()

async def delete_genre(session: AsyncSession, genre_id: int) -> bool:
    """Функция удаляет жанр по его id

    Args:
        session (AsyncSession): Активная асинхронная сессия
        genre_id (int): Идентификационный номер жанра

    Returns:
        bool: Подтверждение был ли жанр действительно удален (True) или его не было в БД (False)
    """    
    stmt = (
        delete(GenreModel)
        .where(GenreModel.id == genre_id)
        .returning(GenreModel.id) # Возвращает id удаленного объекта или None
    )

    result = await session.scalar(stmt)
    await session.flush()

    return result is not None