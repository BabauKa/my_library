from pydantic import BaseModel, ConfigDict, Field


class BookAddSchema(BaseModel):
    """Схема валидации книги при добавлении в БД"""
    title: str = Field(min_length=1, max_length=255) # Название книги
    author: str = Field(min_length=1, max_length=255) # Автор книги
    year: int = Field(ge=0, le=9999) # Год издания
    pages: int = Field(ge=1, le=9999) # Количество страниц
    is_read: bool = False # Статус прочтения

class BookUpdateSchema(BaseModel):
    """Схема валидации книги при обновлении данных в БД"""
    title: str | None = Field(default=None, min_length=1, max_length=255) # Название книги
    author: str | None = Field(default=None, min_length=1, max_length=255) # Автор книги
    year: int | None = Field(default=None, ge=0, le=9999) # Год издания
    pages: int | None = Field(default=None, ge=1, le=9999) # Количество страниц
    is_read: bool | None = None # Статус прочтения

class BookOutSchema(BaseModel):
    """Схема валидации книги для возвращения данных клиенту"""
    id: int # id книги (создается в БД)
    title: str # Название книги
    author: str # Автор книги
    year: int # Год издания
    pages: int # Количество страниц
    is_read: bool # Статус прочтения

    # Обращение Pydantic к ORM атрибутам модели
    model_config = ConfigDict(from_attributes=True)