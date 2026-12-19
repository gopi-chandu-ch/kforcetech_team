import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.cors import configure_cors


def test_settings_read_lan_cors_values_from_environment(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "")
    monkeypatch.setenv("FRONTEND_PORT", "5180")
    monkeypatch.setenv("LAN_CORS_NETWORKS", "10.20.30.0/24")

    settings = Settings(_env_file=None)

    assert settings.FRONTEND_PORT == 5180
    assert tuple(str(network) for network in settings.lan_cors_networks_list()) == ("10.20.30.0/24",)
    assert settings.cors_origins_list() == [
        "http://localhost:5180",
        "http://127.0.0.1:5180",
    ]


def test_settings_rejects_non_private_cors_networks():
    settings = Settings(_env_file=None, LAN_CORS_NETWORKS="0.0.0.0/0")

    with pytest.raises(ValueError, match="RFC1918"):
        settings.lan_cors_networks_list()


def test_settings_reject_wildcard_cors_origins():
    settings = Settings(_env_file=None, CORS_ORIGINS="*")

    with pytest.raises(ValueError, match="explicit origins"):
        settings.cors_origins_list()


def _client() -> TestClient:
    settings = Settings(
        CORS_ORIGINS="",
        FRONTEND_PORT=5173,
        LAN_CORS_NETWORKS="10.0.0.0/8,172.16.0.0/12,192.168.0.0/16",
    )
    app = FastAPI()
    configure_cors(app, settings)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return TestClient(app)


def _preflight(client: TestClient, origin: str):
    return client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )


def test_cors_allows_configured_lan_and_local_origins_and_rejects_others():
    client = _client()
    for origin in (
        "http://10.42.23.9:5173",
        "http://172.16.8.12:5173",
        "http://172.31.255.254:5173",
        "http://192.168.1.24:5173",
        "http://192.168.1.25:5173",
        "http://192.168.1.200:5173",
        "http://192.168.0.114:5173",
        "http://192.168.137.15:5173",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ):
        response = _preflight(client, origin)
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
        assert response.headers["access-control-allow-credentials"] == "true"
        assert "POST" in response.headers["access-control-allow-methods"]
        allowed_headers = response.headers["access-control-allow-headers"].lower()
        assert "authorization" in allowed_headers
        assert "content-type" in allowed_headers

    for origin in (
        "http://172.15.1.24:5173",
        "http://172.32.1.24:5173",
        "http://192.167.1.24:5173",
        "http://192.168.1.24",
        "http://192.168.1.24:5174",
        "https://192.168.1.24:5173",
        "http://192.168.1.24:5173/path",
        "http://203.0.113.24:5173",
        "http://evil.example:5173",
    ):
        assert _preflight(client, origin).status_code == 400
