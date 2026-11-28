import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_health_check_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["school_code"] == "221311"
    assert data["academic_year"] == "2026/2027"

@pytest.mark.asyncio
async def test_unauthenticated_protected_route(client: AsyncClient):
    # Attempting to access protected settings without token should return 401
    response = await client.get("/api/v1/settings")
    assert response.status_code == 401
