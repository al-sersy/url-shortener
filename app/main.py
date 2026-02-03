# Copyright (c) 2026 Ahmed Al-Sersy
# Licensed under the MIT License - see LICENSE file for details

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import urls, redirects
from app.core.config import settings

app = FastAPI(
    title="URL Shortener API",
    description="A production-style URL shortener with FastAPI, PostgreSQL, and Redis",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(urls.router, prefix="/api/v1", tags=["URLs"])
app.include_router(redirects.router, prefix="/r", tags=["Redirects"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "URL Shortener API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}
