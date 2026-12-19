from fastapi import APIRouter

from database import SessionDep
from schemas.books import BookAddSchema, BookOutSchema, BookUpdateSchema

book_router = APIRouter(
    prefix="/books",
    tags=["Книги"]
)