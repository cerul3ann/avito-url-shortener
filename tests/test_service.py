from src.constants import DEFAULT_SLUG_LENGTH
from src.service import generate_short_url, get_url_by_slug

TEST_LONG_URL = "https://google.com"


async def test_generate_short_url_returns_string(session):
    short_url = await generate_short_url(TEST_LONG_URL, session)

    assert isinstance(short_url, str)
    assert len(short_url) == DEFAULT_SLUG_LENGTH


async def test_get_url_by_slug_returns_saved_url(session):
    slug = await generate_short_url(TEST_LONG_URL, session)
    long_url = await get_url_by_slug(slug, session)

    assert long_url == TEST_LONG_URL
