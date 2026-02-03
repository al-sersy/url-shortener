import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.session import Base, get_db
from app.models.url import ShortenedURL

# Create in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db_session():
    """Create a fresh database for each test"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db_session):
    """Create a test client with dependency override"""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# Test 1: Create shortened URL with valid input
def test_create_shortened_url(client):
    """Test creating a shortened URL"""
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com", "expires_in_days": 30}
    )
    assert response.status_code == 201
    data = response.json()
    assert "short_url" in data
    assert "code" in data
    assert "expires_at" in data
    assert data["code"] != ""


# Test 2: Create shortened URL with custom alias
def test_create_shortened_url_with_custom_alias(client):
    """Test creating a shortened URL with custom alias"""
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com", "custom_alias": "mylink"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["code"] == "mylink"


# Test 3: Custom alias already taken
def test_custom_alias_already_taken(client):
    """Test that duplicate custom aliases are rejected"""
    # Create first URL with custom alias
    client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com", "custom_alias": "taken"}
    )
    
    # Try to create second URL with same alias
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://another.com", "custom_alias": "taken"}
    )
    assert response.status_code == 400
    assert "already taken" in response.json()["detail"]


# Test 4: Invalid URL
def test_invalid_url(client):
    """Test that invalid URLs are rejected"""
    response = client.post(
        "/api/v1/shorten",
        json={"url": "not-a-valid-url"}
    )
    assert response.status_code == 422


# Test 5: Successful redirect
def test_redirect_to_original_url(client, db_session):
    """Test redirecting to the original URL"""
    # Create a shortened URL
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com"}
    )
    code = response.json()["code"]
    
    # Test redirect
    response = client.get(f"/r/{code}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["location"] == "https://example.com/"


# Test 6: Redirect non-existent code
def test_redirect_nonexistent_code(client):
    """Test that non-existent codes return 404"""
    response = client.get("/r/nonexistent")
    assert response.status_code == 404


# Test 7: Get stats for URL
def test_get_url_stats(client, db_session):
    """Test getting statistics for a shortened URL"""
    # Create a shortened URL
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com", "expires_in_days": 30}
    )
    code = response.json()["code"]
    
    # Access it to increment counter
    client.get(f"/r/{code}", follow_redirects=False)
    
    # Get stats
    response = client.get(f"/api/v1/stats/{code}")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == code
    assert data["original_url"] == "https://example.com/"
    assert data["click_count"] >= 1
    assert "created_at" in data
    assert "expires_at" in data


# Test 8: Stats for non-existent code
def test_stats_nonexistent_code(client):
    """Test that stats for non-existent codes return 404"""
    response = client.get("/api/v1/stats/nonexistent")
    assert response.status_code == 404


# Test 9: Expired URL returns 410
def test_expired_url_returns_410(client, db_session):
    """Test that expired URLs return 410 Gone"""
    from datetime import datetime, timedelta
    from app.models.url import ShortenedURL
    
    # Create an expired URL directly in the database
    expired_url = ShortenedURL(
        code="expired",
        original_url="https://example.com",
        expires_at=datetime.utcnow() - timedelta(days=1)  # Expired yesterday
    )
    db_session.add(expired_url)
    db_session.commit()
    
    # Try to redirect
    response = client.get("/r/expired")
    assert response.status_code == 410


# Test 10: Click counting is accurate
def test_click_counting(client, db_session):
    """Test that click counting works correctly"""
    # Create a shortened URL
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com"}
    )
    code = response.json()["code"]
    
    # Access it multiple times
    for _ in range(5):
        client.get(f"/r/{code}", follow_redirects=False)
    
    # Check stats
    response = client.get(f"/api/v1/stats/{code}")
    data = response.json()
    assert data["click_count"] == 5


# Test 11: Invalid custom alias format
def test_invalid_custom_alias_format(client):
    """Test that invalid custom alias formats are rejected"""
    response = client.post(
        "/api/v1/shorten",
        json={"url": "https://example.com", "custom_alias": "my link!"}
    )
    assert response.status_code == 422


# Test 12: Root and health endpoints
def test_root_endpoint(client):
    """Test root endpoint"""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health_endpoint(client):
    """Test health check endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
