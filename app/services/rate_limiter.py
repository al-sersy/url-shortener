import redis
import time
from typing import Optional
from app.core.config import settings


class RateLimiter:
    """Token bucket rate limiter using Redis"""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.rate_limit = settings.RATE_LIMIT_PER_MINUTE
    
    def is_allowed(self, identifier: str) -> bool:
        """Check if request is allowed under rate limit"""
        try:
            key = f"ratelimit:{identifier}"
            current_time = int(time.time())
            window_start = current_time - 60  # 1 minute window
            
            # Use Redis pipeline for atomic operations
            pipe = self.redis_client.pipeline()
            
            # Remove old entries outside the window
            pipe.zremrangebyscore(key, 0, window_start)
            
            # Count requests in current window
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {str(current_time): current_time})
            
            # Set expiration
            pipe.expire(key, 60)
            
            results = pipe.execute()
            
            # Check if under limit (count before adding)
            request_count = results[1]
            
            return request_count < self.rate_limit
            
        except Exception:
            # Fail open - allow request if Redis is down
            return True
    
    def close(self):
        """Close Redis connection"""
        try:
            self.redis_client.close()
        except Exception:
            pass


# Global rate limiter instance
rate_limiter = RateLimiter()
