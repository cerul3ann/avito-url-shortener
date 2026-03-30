from pydantic import BaseModel


class ShortUrlRequest(BaseModel):
    long_url: str


class ShortUrlResponse(BaseModel):
    data: str
