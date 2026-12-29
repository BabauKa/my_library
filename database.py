from typing import Annotated

from fastapi import Depends
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from config import settings

# Движок БД
engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)

# Включение поддержки внешних ключей для каждого нового соединения с БД
# т.к. в sqlite по умолчанию эта настройка выключена
# Это нужно, чтобы база данных выбрасывала ошибку несуществующих id у внешнего ключа
# и при удалении срабатывала инструкция ON DELETE SET NULL
@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(
    dbapi_connection, # сырое соединение с драйвером
    _connection_record # данные о соединение в этом пуле
):
    cursor = dbapi_connection.cursor() # курсор, который умеет выполнять SQL-команды и читать результаты
    cursor.execute("PRAGMA foreign_keys=ON") # Отправка SQL-команды "включить внешний ключ"
    cursor.close() # закрыть курсор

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