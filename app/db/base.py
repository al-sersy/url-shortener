# Import all models here for Alembic auto-generation
from app.db.session import Base
from app.models.url import ShortenedURL

__all__ = ["Base"]
