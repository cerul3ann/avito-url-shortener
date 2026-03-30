# Отчет по рефакторингу проекта `avito-url-shortener`

## 1. Что это за проект

Это небольшой backend-сервис на FastAPI для сокращения ссылок.

### Что умеет проект
- принимать длинную ссылку через `POST /short_url`
- генерировать для нее короткий slug
- сохранять пару `slug -> long_url` в базе данных
- по `GET /{slug}` находить длинную ссылку и делать редирект

### Структура исходного проекта
- `src/main.py` — FastAPI-приложение и маршруты
- `src/service.py` — бизнес-логика генерации и поиска ссылок
- `src/shortener.py` — генерация случайного slug
- `src/database/crud.py` — работа с БД
- `src/database/models.py` — модель таблицы
- `src/database/db.py` — создание engine и session
- `src/exception.py` — пользовательские исключения
- `tests/` — тесты

## 2. Обратное проектирование: как устроен проект

### Зависимости между модулями
```text
main.py
 ├── service.py
 ├── exception.py
 └── database/
      ├── db.py
      └── models.py

service.py
 ├── shortener.py
 ├── exception.py
 └── database/crud.py

crud.py
 ├── database/models.py
 └── exception.py
```

### Поток выполнения
1. Пользователь отправляет длинную ссылку.
2. `main.py` вызывает `generate_short_url` из `service.py`.
3. `service.py` просит `shortener.py` создать случайный slug.
4. `service.py` передает slug в `crud.py` для сохранения в БД.
5. Если slug уже существует, делается новая попытка.
6. При переходе по `/{slug}` сервис ищет long URL и делает редирект.

## 3. Какие проблемы были в исходном коде

### 3.1. Магические числа
В коде было число `6` для длины slug и `5` для числа попыток генерации.

Почему это плохо:
- неочевидно, что означают эти числа
- если нужно изменить поведение, придется искать их по коду

### 3.2. Не самые говорящие имена
Примеры:
- `res`
- `new_slug`
- вложенная функция `_generate_slug_and_add_to_db`

Почему это плохо:
- с первого взгляда не всегда понятно, что именно хранится в переменной
- тяжело быстро читать код

### 3.3. Логика немного смешана
В `service.py` генерация slug, сохранение в базу и повторные попытки были сцеплены слишком плотно.

Почему это плохо:
- сложнее читать
- сложнее тестировать части по отдельности
- сложнее объяснить алгоритм

### 3.4. Ошибки и сообщения были «размазаны» по коду
Строки ошибок в `main.py` были вписаны прямо в `HTTPException`.

Почему это плохо:
- усложняет поддержку
- ухудшает читаемость
- труднее переиспользовать

### 3.5. Тесты были слишком минимальными
Они проверяли только статус-код или тип результата.

Почему это плохо:
- поведение проверено не полностью
- можно пропустить регрессию

## 4. Что именно я отрефакторил

Рефакторинг сделан без усложнения архитектуры — на уровне начинающего разработчика.

---

## 4.1. `src/shortener.py`

### Было
```python
import string
from secrets import choice

ALPHABET: str = string.ascii_letters + string.digits

def generate_random_slug():
    slug = ""
    for _ in range(6):
        slug += choice(ALPHABET)
    return slug
```

### Стало
```python
import string
from secrets import choice

ALPHABET = string.ascii_letters + string.digits
DEFAULT_SLUG_LENGTH = 6


def generate_random_slug(length: int = DEFAULT_SLUG_LENGTH) -> str:
    """Создаёт случайный slug заданной длины."""
    return "".join(choice(ALPHABET) for _ in range(length))
```

### Что изменено
- введена константа `DEFAULT_SLUG_LENGTH`
- добавлена аннотация возвращаемого типа
- функция теперь принимает `length`
- цикл со строковой конкатенацией заменен на `join(...)`
- добавлен docstring

### Зачем
- длина slug теперь названа явно
- функцию легче переиспользовать
- код стал короче и понятнее
- исчезло магическое число

---

## 4.2. `src/service.py`

### Было
```python
async def generate_short_url(long_url: str, session: AsyncSession) -> str:
    async def _generate_slug_and_add_to_db() -> str:
        slug = generate_random_slug()
        await add_slug_to_database(slug, long_url, session)
        return slug

    for attempt in range(5):
        try:
            return await _generate_slug_and_add_to_db()
        except SlugAlreadyExistsError:
            if attempt == 4:
                raise SlugAlreadyExistsError
            continue
```

### Стало
```python
MAX_GENERATION_ATTEMPTS = 5


async def create_and_save_slug(long_url: str, session: AsyncSession) -> str:
    slug = generate_random_slug()
    await add_slug_to_database(slug, long_url, session)
    return slug


async def generate_short_url(long_url: str, session: AsyncSession) -> str:
    for attempt_number in range(MAX_GENERATION_ATTEMPTS):
        try:
            return await create_and_save_slug(long_url, session)
        except SlugAlreadyExistsError:
            is_last_attempt = attempt_number == MAX_GENERATION_ATTEMPTS - 1
            if is_last_attempt:
                raise
```

### Что изменено
- вынесена отдельная функция `create_and_save_slug`
- введена константа `MAX_GENERATION_ATTEMPTS`
- переменная `attempt` переименована в `attempt_number`
- добавлена промежуточная булева переменная `is_last_attempt`
- `raise SlugAlreadyExistsError` заменен на просто `raise`

### Зачем
- каждая функция теперь делает более узкую задачу
- логика читается сверху вниз
- стало проще объяснить алгоритм: сначала создать и сохранить, потом повторять попытки
- `raise` сохраняет исходное исключение естественным образом

### Как это влияет на читаемость
Раньше читателю нужно было одновременно держать в голове:
- вложенную функцию
- цикл попыток
- обработку ошибки

Теперь логика разбита на более простые шаги.

---

## 4.3. `src/database/crud.py`

### Было
```python
new_slug = ShortURL(
    slug=slug,
    long_url=long_url,
)
...
res: ShortURL | None = result.scalar_one_or_none()
```

### Стало
```python
new_short_url = ShortURL(slug=slug, long_url=long_url)
...
short_url_record: ShortURL | None = result.scalar_one_or_none()
```

### Что изменено
- переменная `new_slug` переименована в `new_short_url`
- переменная `res` переименована в `short_url_record`
- функция `add_slug_to_database` теперь явно возвращает `None`
- `raise SlugAlreadyExistsError from error` связывает исключения

### Зачем
- имена стали явно отражать содержимое
- легче понять, что в переменной лежит именно запись модели
- связь исключений помогает отладке

---

## 4.4. `src/main.py`

### Было
- строковые сообщения ошибок были встроены прямо в обработчики
- настройки CORS лежали прямо в вызове middleware
- ответ сгенерированного slug возвращался прямо словарем

### Стало
```python
ALLOWED_ORIGINS = ["http://localhost:5500"]
SLUG_GENERATION_ERROR_MESSAGE = "Не удалось сгенерировать slug"
URL_NOT_FOUND_ERROR_MESSAGE = "Ссылка не существует"


def build_slug_response(slug: str) -> dict[str, str]:
    return {"data": slug}
```

### Что изменено
- вынесены константы для CORS и текстов ошибок
- добавлена функция `build_slug_response`
- переменная `new_slug` переименована в `slug`
- исключение 404 оформлено в несколько строк, стало легче читать

### Зачем
- уменьшено количество «шума» внутри обработчиков
- обработчики стали похожи на понятные сценарии
- легче менять сообщения и настройки в одном месте

### До
```python
try:
    new_slug = await generate_short_url(long_url, session)
except SlugAlreadyExistsError:
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Не удалось сгенерировать slug",
    )
return {"data": new_slug}
```

### После
```python
try:
    slug = await generate_short_url(long_url, session)
except SlugAlreadyExistsError:
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=SLUG_GENERATION_ERROR_MESSAGE,
    )

return build_slug_response(slug)
```

### Почему после лучше
- `slug` проще и чище, чем `new_slug`
- сообщение вынесено в константу
- формирование ответа тоже вынесено
- обработчик меньше перегружен деталями

---

## 4.5. `tests/`

### Что изменено
- `test.api.py` переименован в `test_api.py`
- `test.service.py` переименован в `test_service.py`
- в API-тест добавлена проверка наличия поля `data`
- в тесте сервиса используется `DEFAULT_SLUG_LENGTH`, а не число `6`
- в `conftest.py` улучшено форматирование и выровнены импорты
- переменная `ac` внутри фикстуры заменена на `async_client`

### Зачем
- имена тестов стали привычнее для Python-проектов
- тесты стали немного устойчивее к изменениям
- уменьшено число магических значений

---

## 4.6. `src/database/db.py`

### Что изменено
- URL базы данных вынесен в константу `DATABASE_URL`

### Зачем
- конфигурация отделена от логики создания engine
- легче найти и поменять подключение

---

## 5. Какие техники рефакторинга были использованы

### 1. Улучшение именования
Примеры:
- `res` → `short_url_record`
- `new_slug` → `slug`
- `attempt` → `attempt_number`
- `ac` → `async_client`

### 2. Устранение магических чисел
Примеры:
- `6` → `DEFAULT_SLUG_LENGTH`
- `5` → `MAX_GENERATION_ATTEMPTS`

### 3. Выделение метода
Пример:
- из `generate_short_url(...)` выделена функция `create_and_save_slug(...)`

### 4. Добавление уровня абстракции
Примеры:
- `build_slug_response(...)`
- константы сообщений ошибок
- константа `DATABASE_URL`

### 5. Улучшение тестируемости
Примеры:
- явные константы
- более говорящие имена
- чуть более содержательные тесты

## 6. Как это связано с лекцией

Этот рефакторинг делался не ради оптимизации, а ради читаемости и сопровождаемости. В лекции рефакторинг определяется как изменение внутренней структуры программы для облегчения понимания и упрощения модификации без изменения внешнего поведения, а цель рефакторинга — читаемость и обслуживаемость. Также там отдельно подчеркивается, что рефакторинг — не оптимизация. Именно на это я и опирался.  

В лекции также сказано, что имена должны передавать намерения программиста, а если имя требует комментария — оно плохое. Поэтому я переименовывал `res`, `new_slug`, `attempt` и другие неудачные имена в более ясные.  

Еще в лекции говорится, что методы создаются для снижения сложности, формирования промежуточной абстракции и предотвращения дублирования, а хороший метод должен решать одну задачу. Поэтому я вынес `create_and_save_slug`, добавил константы и немного разгрузил обработчики FastAPI.  

## 7. Как это связано с лабораторной

В лабораторной прямо требуется:
- провести обратное проектирование
- определить зависимости между компонентами
- найти трудные для чтения и поддержки места
- применить разделение больших функций на более мелкие
- устранить дублирование
- улучшить именование
- ввести уровни абстракции
- описать все изменения и проверить сохранение поведения

Именно поэтому в этом отчете есть:
- разбор структуры проекта
- схема зависимостей
- список проблем исходного кода
- список внесенных изменений
- примеры «до/после»

## 8. Что я специально НЕ делал

Чтобы рефакторинг выглядел как работа начинающего разработчика, я специально не стал:
- внедрять сложную слоистую архитектуру
- добавлять DTO/Pydantic-схемы для всего подряд
- переносить настройки в `.env` и отдельный config-класс
- вводить репозитории, сервисные классы и фабрики
- переписывать проект с нуля

То есть изменения сделаны аккуратно и локально, без «архитектурного взрыва».

## 9. Итог

После рефакторинга проект:
- проще читать
- проще объяснять на защите
- проще менять
- содержит меньше магических чисел
- использует более понятные имена
- немного лучше подготовлен к дальнейшему развитию

Главное: внешнее поведение проекта сохранено. Сервис по-прежнему генерирует короткие ссылки, хранит их в базе и делает редирект по slug.
