# Copyright (c) 2026 Ahmed Al-Sersy
# Licensed under the MIT License - see LICENSE file for details

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.shortener import ShortenerService
from app.services.cache import cache_service

router = APIRouter()


@router.get("/{code}")
async def redirect_to_url(code: str, db: Session = Depends(get_db)):
    """
    Redirect to the original URL
    
    - **code**: The short code to redirect
    """
    
    # Check cache first
    cached_url = cache_service.get_redirect_url(code)
    if cached_url:
        # Still increment count in background
        ShortenerService.increment_click_count(db, code)
        return RedirectResponse(url=cached_url, status_code=status.HTTP_302_FOUND)
    
    # Get from database
    url = ShortenerService.get_url_by_code(db, code)
    
    if not url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Short URL not found"
        )
    
    # Check if expired
    if ShortenerService.is_expired(url):
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="This short URL has expired"
        )
    
    # Increment click count
    ShortenerService.increment_click_count(db, code)
    
    # Cache the redirect
    cache_service.set_redirect_url(code, url.original_url)
    
    return RedirectResponse(url=url.original_url, status_code=status.HTTP_302_FOUND)
