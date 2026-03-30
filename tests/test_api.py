from httpx import AsyncClient

from src.constants import DEFAULT_SLUG_LENGTH

TEST_LONG_URL = "https://my-site.com"


async def test_generate_slug_returns_success(ac: AsyncClient):
    response = await ac.post("/short_url", json={"long_url": TEST_LONG_URL})

    response_data = response.json()

    assert response.status_code == 200
    assert "data" in response_data
    assert len(response_data["data"]) == DEFAULT_SLUG_LENGTH


async def test_redirect_returns_404_for_unknown_slug(ac: AsyncClient):
    response = await ac.get("/unknown-slug", follow_redirects=False)

    assert response.status_code == 404
    assert response.json()["detail"] == "Ссылка не существует"
