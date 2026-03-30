from sqlalchemy.ext.asyncio import AsyncSession

from src.constants import MAX_GENERATION_ATTEMPTS
from src.database.crud import add_slug_to_database, get_long_url_by_slug_from_database
from src.exception import NoLongUrlFoundError, SlugAlreadyExistsError
from src.shortener import generate_random_slug


async def create_and_save_slug(long_url: str, session: AsyncSession) -> str:
    slug = generate_random_slug()
    await add_slug_to_database(slug, long_url, session)
    return slug


def is_last_generation_attempt(attempt_number: int) -> bool:
    return attempt_number == MAX_GENERATION_ATTEMPTS - 1


async def generate_short_url(long_url: str, session: AsyncSession) -> str:
    for attempt_number in range(MAX_GENERATION_ATTEMPTS):
        try:
            return await create_and_save_slug(long_url, session)
        except SlugAlreadyExistsError:
            if is_last_generation_attempt(attempt_number):
                raise

    raise SlugAlreadyExistsError


async def get_url_by_slug(slug: str, session: AsyncSession) -> str:
    long_url = await get_long_url_by_slug_from_database(slug, session)

    if long_url is None:
        raise NoLongUrlFoundError(slug)

    return long_url
