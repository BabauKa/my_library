from pydantic_settings import BaseSettings, SettingsConfigDict


# Настройки приложения
class Settings(BaseSettings):
    """Класс конфигурации приложения"""

    # === Настройки базы данных
    DATABASE_URL: str = "sqlite+aiosqlite:///./database.db"
    DEBUG: bool = True

    model_config = SettingsConfigDict(
        env_file=".env", # Файл переменного окружения
        env_file_encoding="utf-8", # Кодировка
        extra="ignore", # ignore - отбрасывает переменные, которые не соответствуют объявленным требованиям
    )

# Экземпляр класса
settings = Settings()