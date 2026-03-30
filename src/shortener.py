import string
from secrets import choice

from src.constants import DEFAULT_SLUG_LENGTH

ALPHABET = string.ascii_letters + string.digits


def generate_random_slug(length: int = DEFAULT_SLUG_LENGTH) -> str:
    return "".join(choice(ALPHABET) for _ in range(length))
