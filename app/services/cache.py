import redis
import json
from typing import Optional
from app.core.config import settings


class CacheService:
    """Service for Redis caching operations"""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
    
    def get_redirect_url(self, code: str) -> Optional[str]:
        """Get cached redirect URL"""
        try:
            return self.redis_client.get(f"redirect:{code}")
        except Exception:
            return None
    
    def set_redirect_url(self, code: str, url: str, ttl: Optional[int] = None) -> None:
        """Cache redirect URL"""
        try:
            key = f"redirect:{code}"
            if ttl is None:
                ttl = settings.REDIRECT_CACHE_TTL
            self.redis_client.setex(key, ttl, url)
        except Exception:
            pass  # Fail silently for cache errors
    
    def delete_redirect_url(self, code: str) -> None:
        """Delete cached redirect URL"""
        try:
            self.redis_client.delete(f"redirect:{code}")
        except Exception:
            pass
    
    def close(self):
        """Close Redis connection"""
        try:
            self.redis_client.close()
        except Exception:
            pass


# Global cache service instance
cache_service = CacheService()
