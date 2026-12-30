from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from schemas.genres import GenreOutSchema

# Алиас или аннотированный тип
# Алиас для очистки и нормализации строк
CleanStr = Annotated[
    str,                        # Что ожидается
    StringConstraints(          # Как образом достичь ожидаемого
        strip_whitespace=True,
        to_lower=True,
        min_length=1,
        max_length=255,
    ),
]

class BookAddSchema(BaseModel):
    """Схема валидации книги при добавлении в БД"""

    @field_validator("year")
    @classmethod
    # В сигнатуре int, потому что валидация будет "после" (mode="after")
    # То есть не придет абсолютно любые сырые данные
    def validate_year(cls, value: int) -> int:
        # Текущий год
        current_year = datetime.now().year

        if value > datetime.now().year:
            # Исключение внутри валидатора Pydantic автоматически перехватывается
            # и превращается в ответ FastAPI со статусом 422 Unprocessable Entity
            # с текстом ошибки, который указан в ValueError
            raise ValueError(f"Указанный год издания {value} не может быть больше текущего ({current_year})")

        return value

    title: CleanStr # Название книги
    author: CleanStr # Автор книги
    year: int = Field(ge=0, le=9999) # Год издания
    pages: int = Field(ge=1, le=9999) # Количество страниц
    is_read: bool = False # Статус прочтения
    genre_id: int | None = Field(default=None, ge=1) # id жанра

class BookUpdateSchema(BaseModel):
    """Схема валидации книги при обновлении данных в БД"""

    @field_validator("year")
    @classmethod
    # В сигнатуре int, потому что валидация будет "после" (mode="after")
    # То есть не придет абсолютно любые сырые данные
    def validate_year(cls, value: int) -> int:
        # Текущий год
        current_year = datetime.now().year

        if value > datetime.now().year:
            # Исключение внутри валидатора Pydantic автоматически перехватывается
            # и превращается в ответ FastAPI со статусом 422 Unprocessable Entity
            # с текстом ошибки, который указан в ValueError
            raise ValueError(f"Указанный год издания {value} не может быть больше текущего ({current_year})")

        return value

    title: CleanStr | None = None # Название книги
    author: CleanStr | None = None # Автор книги
    year: int | None = Field(default=None, ge=0, le=9999) # Год издания
    pages: int | None = Field(default=None, ge=1, le=9999) # Количество страниц
    is_read: bool | None = None # Статус прочтения
    genre_id: int | None = Field(default=None, ge=1) # id жанра

class BookOutSchema(BaseModel):
    """Схема валидации книги для возвращения данных клиенту"""
    id: int # id книги (создается в БД)
    title: str # Название книги
    author: str # Автор книги
    year: int # Год издания
    pages: int # Количество страниц
    is_read: bool # Статус прочтения
    genre: GenreOutSchema | None # Внутри поля вложенная схема GenreOutSchema

    # Обращение Pydantic к ORM атрибутам модели
    model_config = ConfigDict(from_attributes=True)