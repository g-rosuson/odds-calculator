"""Price a fixture."""

import asyncio
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI

from app.config import get_settings
from app.main import create_app


def test_http_prd_fix_008_no_published_ratings(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """HTTP-PRD-FIX-008. Status 503, code model_unavailable, message non-empty."""
    artifact_dir = tmp_path / "no-artifact"
    monkeypatch.setenv("ARTIFACT_DIR", str(artifact_dir))
    get_settings.cache_clear()
    try:
        response = asyncio.run(
            _started_get(
                create_app(),
                "/api/v1/predictions/1/2",
                {"competition_id": "1", "season_id": "2024"},
            )
        )
    finally:
        get_settings.cache_clear()

    assert not artifact_dir.exists()
    assert response.status_code == 503
    detail = _detail(response)
    assert detail["code"] == "model_unavailable"
    assert detail["message"]


def test_malformed_parameter_uses_the_http_error_body() -> None:
    """A malformed parameter is status 400 and code invalid_parameters."""
    response = asyncio.run(
        _started_get(
            create_app(),
            "/api/v1/predictions/1/2",
            {"competition_id": "nope", "season_id": "2024"},
        )
    )
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


def _detail(response: httpx.Response) -> dict[str, str]:
    body = response.json()
    assert set(body) == {"detail"}
    detail = body["detail"]
    assert set(detail) == {"code", "message"}
    assert isinstance(detail["code"], str)
    assert isinstance(detail["message"], str)
    return detail


async def _started_get(
    application: FastAPI, path: str, params: dict[str, str]
) -> httpx.Response:
    async with application.router.lifespan_context(application):
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            return await client.get(path, params=params)
