import csv
from collections.abc import Sequence
from io import StringIO

from pydantic import ValidationError

from database import new_async_session
from models.books import BookModel
from schemas.books import BookAddSchema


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

async def csv_to_book(csv_text: str) -> None:
    """Функция читает строки из оперативной памяти, формирует данные по модели BookModel и добавляет их в базу данных

    Args:
        csv_text (str): Сырая строка из CSV-файла
    """
    # Создается виртуальный файл с текстом csv_text
    # DictReader читает первую строчку и запоминает ее как будущие колонки для словаря
    # {"title": "...", "author": "..."}
    # Так как это объект-итератор, то объект передается построчно
    reader = csv.DictReader(StringIO(csv_text))

    # Сюда добавляются модели, чтобы сложить их в очередь на добавление в БД
    book_to_add = []

    try:
        # Перебирается список словарей
        for row in reader:
            # Валидация словаря по схеме BookAddSchema
            validate_book = BookAddSchema.model_validate(row)
            # Распаковка валидного словаря в модель BookModel
            new_book = BookModel(**validate_book.model_dump())
            # Добавление в очередь на добавление в БД
            book_to_add.append(new_book)

        # Если список книг имеет элементы - добавление в очередь и в саму БД
        if book_to_add:
                # Сессия нужна в этой функции, а не в эндпоинте, ибо после выполнения эндпоинта
                # сессия бы закрыла и книги невозможно было бы записать в базу данных
                async with new_async_session() as session, session.begin():
                    session.add_all(book_to_add)
            # При обработки может упасть, поэтому ловим любую ошибку
    except (ValidationError, Exception) as err:  # noqa: BLE001
        print(f"Ошибка в фоновом импорте CSV: {err}")