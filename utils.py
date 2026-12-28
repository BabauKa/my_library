import csv
from collections.abc import Sequence
from io import StringIO

from models.books import BookModel


# Здесь асинхронность не нужна, так как процесс происходит на стороне сервера, а значит
# задействован процессор и оперативная память
def book_to_csv(books: Sequence[BookModel]) -> StringIO:
    """Функция формирует CSV-файл в оперативной памяти из коллекции объектов BookModel

    Args:
        books (Sequence[BookModel]): Коллекция объектов BookModel

    Returns:
        StringIO: Потоковый буфер в оперативной памяти с готовым CSV-файлом
    """
    # Виртуальный файл для записи и чтения текста в оперативной памяти
    # без создания на диске
    buffer = StringIO()

    # Для корректного отображения кириллицы
    buffer.write("\ufeff")

    # Объект для построчной записи данных в CSV-формате
    # Он уже записывает по правилам CSV данные во внутрь буфера
    writer = csv.writer(buffer)

    # Получение списка всех колонок таблицы BookModel и отсеивание технических полей
    columns_from_model = BookModel.__table__.columns.keys()
    not_allowed_columns = {"genre_id", "created_at", "updated_at"}
    columns = [
        column for column in columns_from_model
        if column not in not_allowed_columns
    ]

    # Первая строка - заголовки столбцов таблицы
    writer.writerow(columns)

    # Построчное извлечение значений атрибутов у каждой книги и запись в буфер
    for book in books:
        row = [getattr(book, col) for col in columns]
        writer.writerow(row)

    # Возвращения курсора на нулевую позицию (начало файла),
    # иначе при чтении буфер окажется пустым
    buffer.seek(0)
    return buffer