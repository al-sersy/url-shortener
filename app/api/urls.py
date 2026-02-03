# Copyright (c) 2026 Ahmed Al-Sersy
# Licensed under the MIT License - see LICENSE file for details

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from datetime import datetime

from app.db.session import get_db
from app.schemas.url import ShortenURLRequest, ShortenURLResponse, URLStatsResponse
from app.services.shortener import ShortenerService
from app.services.cache import cache_service
from app.services.rate_limiter import rate_limiter
from app.core.config import settings

router = APIRouter()


@router.post("/shorten", response_model=ShortenURLResponse, status_code=status.HTTP_201_CREATED)
async def shorten_url(
    request: Request,
    url_request: ShortenURLRequest,
    db: Session = Depends(get_db)
):
    """
    Create a shortened URL
    
    - **url**: The original URL to shorten (required)
    - **custom_alias**: Optional custom alias (3-20 chars, alphanumeric, hyphens, underscores)
    - **expires_in_days**: Optional expiration in days (1-365)
    """
    
    # Rate limiting check
    client_ip = request.client.host
    if not rate_limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please try again later."
        )
    
    try:
        # Create shortened URL
        shortened_url = ShortenerService.create_short_url(
            db=db,
            original_url=str(url_request.url),
            custom_alias=url_request.custom_alias,
            expires_in_days=url_request.expires_in_days
        )
        
        # Cache the redirect
        if shortened_url.expires_at:
            ttl = int((shortened_url.expires_at - datetime.utcnow()).total_seconds())
            if ttl > 0:
                cache_service.set_redirect_url(shortened_url.code, shortened_url.original_url, ttl)
        else:
            cache_service.set_redirect_url(shortened_url.code, shortened_url.original_url)
        
        # Build response
        short_url = f"{settings.BASE_URL}/r/{shortened_url.code}"
        
        return ShortenURLResponse(
            short_url=short_url,
            code=shortened_url.code,
            expires_at=shortened_url.expires_at
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create shortened URL"
        )


@router.get("/stats/{code}", response_model=URLStatsResponse)
async def get_stats(code: str, db: Session = Depends(get_db)):
    """
    Get statistics for a shortened URL
    
    - **code**: The short code to get stats for
    """
    
    url = ShortenerService.get_url_by_code(db, code)
    
    if not url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found"
        )
    
    return URLStatsResponse(
        code=url.code,
        original_url=url.original_url,
        created_at=url.created_at,
        expires_at=url.expires_at,
        click_count=url.click_count,
        last_accessed_at=url.last_accessed_at,
        is_active=url.is_active
    )
