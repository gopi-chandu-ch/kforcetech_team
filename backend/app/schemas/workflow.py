from pydantic import BaseModel, Field


class ReviewDecision(BaseModel):
    comments: str | None = Field(default=None, max_length=4000)


class PageParams(BaseModel):
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)
