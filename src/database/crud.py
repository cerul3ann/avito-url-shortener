from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.database.models import ShortURL
from src.exception import SlugAlreadyExistsError


def build_short_url_record(slug: str, long_url: str) -> ShortURL:
    return ShortURL(slug=slug, long_url=long_url)


async def save_short_url_record(record: ShortURL, session: AsyncSession) -> None:
    session.add(record)

    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise SlugAlreadyExistsError from error


async def add_slug_to_database(
    slug: str,
    long_url: str,
    session: AsyncSession,
) -> None:
    short_url_record = build_short_url_record(slug, long_url)
    await save_short_url_record(short_url_record, session)


async def get_short_url_record_by_slug(
    slug: str,
    session: AsyncSession,
) -> ShortURL | None:
    query = select(ShortURL).filter_by(slug=slug)
    result = await session.execute(query)
    return result.scalar_one_or_none()


async def get_long_url_by_slug_from_database(
    slug: str,
    session: AsyncSession,
) -> str | None:
    short_url_record = await get_short_url_record_by_slug(slug, session)

    if short_url_record is None:
        return None

    return short_url_record.long_url
