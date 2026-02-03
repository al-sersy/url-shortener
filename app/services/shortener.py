# Copyright (c) 2026 Ahmed Al-Sersy
# Licensed under the MIT License - see LICENSE file for details

import string
import random
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import update
from app.models.url import ShortenedURL


class ShortenerService:
    """Service for URL shortening operations"""
    
    CODE_LENGTH = 6
    CODE_CHARS = string.ascii_letters + string.digits
    
    @classmethod
    def generate_code(cls, length: int = CODE_LENGTH) -> str:
        """Generate a random short code"""
        return ''.join(random.choices(cls.CODE_CHARS, k=length))
    
    @classmethod
    def create_short_url(
        cls,
        db: Session,
        original_url: str,
        custom_alias: Optional[str] = None,
        expires_in_days: Optional[int] = None
    ) -> ShortenedURL:
        """Create a new shortened URL"""
        
        # Use custom alias or generate a unique code
        if custom_alias:
            # Check if custom alias already exists
            existing = db.query(ShortenedURL).filter(
                ShortenedURL.code == custom_alias
            ).first()
            if existing:
                raise ValueError(f"Custom alias '{custom_alias}' is already taken")
            code = custom_alias
        else:
            # Generate unique code
            max_attempts = 10
            for _ in range(max_attempts):
                code = cls.generate_code()
                existing = db.query(ShortenedURL).filter(
                    ShortenedURL.code == code
                ).first()
                if not existing:
                    break
            else:
                raise RuntimeError("Failed to generate unique code")
        
        # Calculate expiration date
        expires_at = None
        if expires_in_days:
            expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
        
        # Create new shortened URL
        shortened_url = ShortenedURL(
            code=code,
            original_url=str(original_url),
            expires_at=expires_at
        )
        
        db.add(shortened_url)
        db.commit()
        db.refresh(shortened_url)
        
        return shortened_url
    
    @classmethod
    def get_url_by_code(cls, db: Session, code: str) -> Optional[ShortenedURL]:
        """Get URL by code"""
        return db.query(ShortenedURL).filter(
            ShortenedURL.code == code,
            ShortenedURL.is_active == True
        ).first()
    
    @classmethod
    def increment_click_count(cls, db: Session, code: str) -> None:
        """Increment click count for a URL (thread-safe)"""
        db.execute(
            update(ShortenedURL)
            .where(ShortenedURL.code == code)
            .values(
                click_count=ShortenedURL.click_count + 1,
                last_accessed_at=datetime.utcnow()
            )
        )
        db.commit()
    
    @classmethod
    def is_expired(cls, url: ShortenedURL) -> bool:
        """Check if URL has expired"""
        if url.expires_at is None:
            return False
        return datetime.utcnow() > url.expires_at
