from pydantic_settings import BaseSettings, SettingsConfigDict


# Настройки приложения
class Settings(BaseSettings):
    """Класс конфигурации приложения"""

    # === Настройки базы данных
    DATABASE_URL: str = "sqlite+aiosqlite:///./database.db"
    DEBUG: bool = True

    # === Настройки FastAPI
    TITLE: str = "My Library"
    DESCRIPTION: str = "Личная библиотека прочтенных или начатых книг"
    VERSION: str = "1.0.0"
    DOCS_URL: str | None = "/docs"
    REDOC_URL: str | None = "/redoc"

    # === Настройка uvicorn
    DEV_MODE: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env", # Файл переменного окружения
        env_file_encoding="utf-8", # Кодировка
        extra="ignore", # ignore - отбрасывает переменные, которые не соответствуют объявленным требованиям
    )

# Экземпляр класса
settings = Settings()