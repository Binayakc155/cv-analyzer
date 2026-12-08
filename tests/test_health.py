import asyncio

import httpx

from app.main import app


def test_health_check() -> None:
    async def request_health() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/health")

    response = asyncio.run(request_health())

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "CV Analyzer API",
        "phase": "12K",
    }


def test_database_health_reports_ready_with_configured_database() -> None:
    async def request_database_health() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.get("/health/database")

    response = asyncio.run(request_database_health())
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ready"}
