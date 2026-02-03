from pydantic import BaseModel, Field, HttpUrl, field_validator
from datetime import datetime
from typing import Optional


class ShortenURLRequest(BaseModel):
    url: HttpUrl
    custom_alias: Optional[str] = Field(None, min_length=3, max_length=20)
    expires_in_days: Optional[int] = Field(None, ge=1, le=365)

    @field_validator('custom_alias')
    @classmethod
    def validate_custom_alias(cls, v):
        if v is not None:
            # Only allow alphanumeric characters and hyphens/underscores
            if not all(c.isalnum() or c in '-_' for c in v):
                raise ValueError('Custom alias must contain only alphanumeric characters, hyphens, or underscores')
        return v


class ShortenURLResponse(BaseModel):
    short_url: str
    code: str
    expires_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class URLStatsResponse(BaseModel):
    code: str
    original_url: str
    created_at: datetime
    expires_at: Optional[datetime] = None
    click_count: int
    last_accessed_at: Optional[datetime] = None
    is_active: bool

    class Config:
        from_attributes = True
