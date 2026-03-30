class ShortenerBaseError(Exception):
    """Базовая ошибка сервиса сокращения ссылок."""


class NoLongUrlFoundError(ShortenerBaseError):
    """Возникает, когда slug не найден в базе данных."""


class SlugAlreadyExistsError(ShortenerBaseError):
    """Возникает, когда сгенерированный slug уже существует."""
