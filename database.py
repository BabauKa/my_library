from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import settings

# Движок БД
engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)

# Фабрика асинхронных сессий
new_async_session = async_sessionmaker(
    engine, 
    expire_on_commit=False, # Не стирать данные у объекта Python
)

# Зависимость для FastAPI
async def get_db():
    # session.begin() берет на себя весь цикл жизни транзакции: commit, rollback
    # new_async_session в конце закрывает саму сессию
    async with new_async_session() as session, session.begin():
        yield session

# Аннотация типа для FastAPI
SessionDep = Annotated[AsyncSession, Depends(get_db)]