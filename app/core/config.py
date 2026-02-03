from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://urlshortener:changeme123@db:5432/urlshortener"
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    
    # Application
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    BASE_URL: str = "http://localhost:8000"
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 10
    
    # Cache
    REDIRECT_CACHE_TTL: int = 300
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
