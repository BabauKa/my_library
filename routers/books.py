from fastapi import APIRouter, status

from crud import create_book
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

    new_book = await create_book(session, book_data)
    return BookOutSchema.model_validate(new_book)