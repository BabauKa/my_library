from fastapi import APIRouter, status

from crud import create_book, get_books
from database import SessionDep
from schemas.books import BookAddSchema, BookOutSchema, BookUpdateSchema

book_router = APIRouter(
    prefix="/books",
    tags=["Книги"]
)

@book_router.post("", status_code=status.HTTP_201_CREATED)
async def add_book(
    session: SessionDep,
    book_data: BookAddSchema,
) -> BookOutSchema:
    """Эндпоинт для добавления новой книги в базу данных

    Args:
        session (SessionDep): Активная асинхронная сессия
        book_data (BookAddSchema): Данные в формате JSON соответствующие Pydantic-схеме BookAddSchema

    Returns:
        BookOutSchema: Данные в формате JSON соответствующие Pydantic-схеме BookOutSchema
    """
    # TODO: Добавить проверку на дубликаты
    new_book = await create_book(session, book_data)
    return BookOutSchema.model_validate(new_book)
