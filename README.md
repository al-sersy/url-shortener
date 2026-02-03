# URL Shortener

A production-style URL shortener built with FastAPI, PostgreSQL, and Redis. Features include custom aliases, expiration dates, click tracking, rate limiting, and Redis caching for optimal performance.

## Features

- ✅ **URL Shortening**: Convert long URLs into short, shareable links
- ✅ **Custom Aliases**: Create memorable short links with custom names
- ✅ **Expiration**: Set optional expiration dates for links (1-365 days)
- ✅ **Click Tracking**: Track click counts and last access time
- ✅ **Statistics**: View detailed statistics for any short URL
- ✅ **Redis Caching**: Fast redirects with intelligent caching
- ✅ **Rate Limiting**: Token bucket rate limiting per IP address
- ✅ **Concurrent Safe**: Thread-safe click counting using database atomic operations
- ✅ **Full Test Coverage**: 12+ comprehensive pytest tests

## Tech Stack

- **Backend**: Python 3.11 + FastAPI
- **Database**: PostgreSQL 15
- **Cache**: Redis 7
- **ORM**: SQLAlchemy 2.0
- **Migrations**: Alembic
- **Testing**: pytest with in-memory SQLite
- **Containerization**: Docker + Docker Compose

## Project Structure

```
url-shortener/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── __init__.py
│   │   ├── urls.py            # Shorten & stats endpoints
│   │   └── redirects.py       # Redirect endpoint
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py          # Configuration settings
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py            # Base imports for Alembic
│   │   └── session.py         # Database session management
│   ├── models/
│   │   ├── __init__.py
│   │   └── url.py             # ShortenedURL model
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── url.py             # Pydantic schemas
│   └── services/
│       ├── __init__.py
│       ├── shortener.py       # URL shortening logic
│       ├── cache.py           # Redis caching
│       └── rate_limiter.py    # Rate limiting logic
├── alembic/
│   ├── versions/
│   │   └── 001_initial_migration.py
│   ├── env.py
│   └── script.py.mako
├── tests/
│   ├── __init__.py
│   └── test_api.py            # Comprehensive API tests
├── .env.example               # Environment variables template
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pytest.ini
├── requirements.txt
└── README.md
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Git

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd url-shortener
   ```

2. **Create environment file**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` if needed (default values work for local development).

3. **Start the services**
   ```bash
   docker-compose up --build
   ```
   
   This will:
   - Build the FastAPI application
   - Start PostgreSQL database
   - Start Redis cache
   - Run Alembic migrations
   - Start the API server on `http://localhost:8000`

4. **Verify the installation**
   ```bash
   curl http://localhost:8000/health
   ```

5. **Access API documentation**
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

## API Usage

### 1. Shorten a URL

**Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/shorten" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://example.com/very/long/url/that/needs/shortening",
    "expires_in_days": 30
  }'
```

**Response:**
```json
{
  "short_url": "http://localhost:8000/r/abc123",
  "code": "abc123",
  "expires_at": "2026-03-05T12:00:00Z"
}
```

### 2. Shorten with Custom Alias

**Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/shorten" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://github.com/fastapi/fastapi",
    "custom_alias": "fastapi-repo"
  }'
```

**Response:**
```json
{
  "short_url": "http://localhost:8000/r/fastapi-repo",
  "code": "fastapi-repo",
  "expires_at": null
}
```

### 3. Access a Short URL (Redirect)

**Request:**
```bash
curl -L "http://localhost:8000/r/abc123"
```

**Response:**
- HTTP 302 redirect to the original URL
- Increments click counter
- Updates last_accessed_at timestamp

### 4. Get Statistics

**Request:**
```bash
curl "http://localhost:8000/api/v1/stats/abc123"
```

**Response:**
```json
{
  "code": "abc123",
  "original_url": "https://example.com/very/long/url/that/needs/shortening",
  "created_at": "2026-02-03T12:00:00Z",
  "expires_at": "2026-03-05T12:00:00Z",
  "click_count": 42,
  "last_accessed_at": "2026-02-03T14:30:00Z",
  "is_active": true
}
```

## Testing

Run the test suite with pytest:

```bash
# Install dependencies (if running locally without Docker)
pip install -r requirements.txt

# Run tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html
```

**Test Coverage:**
- ✅ Create shortened URL
- ✅ Create with custom alias
- ✅ Duplicate custom alias rejection
- ✅ Invalid URL validation
- ✅ Successful redirect
- ✅ Non-existent code handling
- ✅ URL statistics
- ✅ Stats for non-existent code
- ✅ Expired URL handling (410 Gone)
- ✅ Click counting accuracy
- ✅ Invalid custom alias format
- ✅ Health check endpoints

## Database Migrations

### Create a new migration

```bash
# Inside the Docker container
docker-compose exec api alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec api alembic upgrade head

# Rollback one migration
docker-compose exec api alembic downgrade -1
```

## Design Notes & Tradeoffs

### Architecture Decisions

1. **Click Counting**
   - Uses database-level atomic increment (`UPDATE ... SET click_count = click_count + 1`)
   - Ensures accuracy under concurrent access without application-level locking
   - Tradeoff: Small write penalty, but guarantees correctness

2. **Redis Caching Strategy**
   - Redirects are cached in Redis with TTL aligned to expiration
   - Cache-aside pattern: Check cache → Miss → Query DB → Update cache
   - Tradeoff: Eventual consistency for click counts (incremented even on cache hits)

3. **Rate Limiting**
   - Token bucket algorithm using Redis sorted sets
   - Sliding window of 1 minute per IP address
   - Tradeoff: Fails open if Redis is unavailable (availability over strict rate limiting)

4. **URL Code Generation**
   - 6-character alphanumeric codes (62^6 = ~56 billion combinations)
   - Random generation with collision retry (max 10 attempts)
   - Tradeoff: Simple and fast, but not sequential (no analytics on growth patterns)

5. **Expiration Handling**
   - Soft delete approach: URLs remain in DB but return 410 Gone when accessed
   - No background job to purge expired URLs
   - Tradeoff: Simpler implementation, but accumulates expired data

6. **Database Schema**
   - Single table design with indexes on `code` and `id`
   - Timezone-aware timestamps (UTC)
   - Tradeoff: Simple and performant for this use case

### Performance Considerations

- **Read-Heavy Optimization**: Redis cache dramatically reduces database load for popular links
- **Write Performance**: Atomic increments prevent race conditions without locks
- **Scalability**: Stateless API design allows horizontal scaling
- **Connection Pooling**: SQLAlchemy connection pool reuses database connections

### Security Considerations

- **Rate Limiting**: Prevents abuse and DDoS attacks on the shorten endpoint
- **URL Validation**: Pydantic validates URLs before processing
- **Custom Alias Validation**: Restricts characters to prevent injection attacks
- **Input Sanitization**: SQLAlchemy ORM protects against SQL injection

### Production Readiness Checklist

- ✅ Docker containerization
- ✅ Health check endpoints
- ✅ Database migrations
- ✅ Comprehensive tests
- ✅ Error handling
- ✅ Rate limiting
- ✅ Caching layer
- ⚠️ Missing: Authentication/API keys
- ⚠️ Missing: Monitoring & observability (Prometheus, logging)
- ⚠️ Missing: HTTPS/TLS configuration
- ⚠️ Missing: Background job for expired URL cleanup

## Configuration

Environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql://...` | PostgreSQL connection string |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection string |
| `BASE_URL` | `http://localhost:8000` | Base URL for short links |
| `RATE_LIMIT_PER_MINUTE` | `10` | Max requests per IP per minute |
| `REDIRECT_CACHE_TTL` | `300` | Redis cache TTL in seconds |

## Troubleshooting

### Database connection issues
```bash
# Check if PostgreSQL is ready
docker-compose exec db pg_isready -U urlshortener

# View logs
docker-compose logs db
```

### Redis connection issues
```bash
# Check Redis connectivity
docker-compose exec redis redis-cli ping

# View logs
docker-compose logs redis
```

### API not starting
```bash
# View API logs
docker-compose logs api

# Restart services
docker-compose restart api
```

## Author

**Ahmed Al-Sersy** ([@al-sersy](https://github.com/al-sersy))

## License

MIT License - Copyright (c) 2026 al-sersy

See [LICENSE](LICENSE) file for details. Feel free to use this project for learning or production purposes.

## Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new features
4. Ensure all tests pass
5. Submit a pull request

---

Built with ❤️ using FastAPI, PostgreSQL, and Redis

**Copyright © 2026 Ahmed Al-Sersy. All rights reserved.**
