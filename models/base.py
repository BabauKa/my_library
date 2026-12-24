from sqlalchemy.orm import DeclarativeBase


# Базовый класс, от которого наследуются остальные модели
class Base(DeclarativeBase):
    pass