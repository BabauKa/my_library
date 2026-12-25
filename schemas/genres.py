from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

FormatterStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=1,
        max_length=100,
    )
]

class GenreAddSchema(BaseModel):
    """Схема валидации жанра при добавлении в БД"""
    title: FormatterStr

class GenreOutSchema(BaseModel):
    """Схема валидации жанра для возвращения данных клиенту"""
    id: int
    title: str

    model_config = ConfigDict(from_attributes=True)