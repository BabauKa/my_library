from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from config import settings
from database import engine
from routers.books import book_router
from routers.genres import genre_router


# Работает при жизненном цикле FastAPI
@asynccontextmanager
async def lifespan(app: FastAPI):
        # Код при старте приложения
        print("Приложение на FastAPI успешно запущено")
        
        yield # Точка замерания. Разделение старта и выключения
    
        # Код при заверешении работы приложения
        await engine.dispose() # Закрытие всех соединений с БД
        print("Приложение завершило свою работу")
    
# Экземпляр FastAPI
app = FastAPI(
    title=settings.TITLE,
    description=settings.DESCRIPTION,
    version=settings.VERSION,
    docs_url=settings.DOCS_URL,
    redoc_url=settings.REDOC_URL,
    lifespan=lifespan,
)

# Подключенные роутеры
app.include_router(book_router)
app.include_router(genre_router)

@app.get("/")
def check_health():
    return {"status": "All system clean"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app", 
        host=settings.HOST, 
        port=settings.PORT, 
        reload=settings.DEV_MODE,
)
