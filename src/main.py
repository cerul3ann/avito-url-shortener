from contextlib import asynccontextmanager
from typing import Annotated, AsyncGenerator

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.constants import (
    DEFAULT_ALLOWED_ORIGINS,
    SLUG_GENERATION_ERROR_MESSAGE,
    URL_NOT_FOUND_ERROR_MESSAGE,
)
from src.database.db import engine, new_session
from src.database.models import Base
from src.exception import NoLongUrlFoundError, SlugAlreadyExistsError
from src.schemas import ShortUrlRequest, ShortUrlResponse
from src.service import generate_short_url, get_url_by_slug


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=DEFAULT_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with new_session() as session:
        yield session


def build_slug_response(slug: str) -> ShortUrlResponse:
    return ShortUrlResponse(data=slug)


@app.post("/short_url", status_code=status.HTTP_200_OK, response_model=ShortUrlResponse)
async def generate_slug(
    payload: ShortUrlRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    try:
        slug = await generate_short_url(payload.long_url, session)
    except SlugAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=SLUG_GENERATION_ERROR_MESSAGE,
        )

    return build_slug_response(slug)


@app.get("/{slug}")
async def redirect_to_url(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    try:
        long_url = await get_url_by_slug(slug, session)
    except NoLongUrlFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=URL_NOT_FOUND_ERROR_MESSAGE,
        )

    return RedirectResponse(url=long_url, status_code=status.HTTP_302_FOUND)
