from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dockerfile_runs_installed_betfolio_entrypoint() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text()

    assert "uv sync --frozen --no-dev" in dockerfile
    assert 'CMD ["betfolio"]' in dockerfile
    assert "BETFOLIO_HOST=0.0.0.0" in dockerfile  # noqa: S104
    assert "BETFOLIO_DB=/data/betfolio.sqlite3" in dockerfile
    assert "EXPOSE 8080" in dockerfile


def test_fly_config_uses_single_service_volume_and_health_check() -> None:
    config = tomllib.loads((ROOT / "fly.toml").read_text())

    assert config["http_service"]["internal_port"] == 8080
    assert config["http_service"]["auto_stop_machines"] == "off"
    assert config["http_service"]["min_machines_running"] == 1
    assert config["http_service"]["checks"][0]["path"] == "/healthz"
    assert config["http_service"]["checks"][0]["headers"]["Host"] == "betfolio-test.fly.dev"
    assert config["mounts"]["source"] == "betfolio_auth_data"
    assert config["mounts"]["destination"] == "/data"
    assert config["env"]["BETFOLIO_DB"] == "/data/betfolio.sqlite3"
    assert config["env"]["BETFOLIO_DEV"] == "0"
    assert config["env"]["BETFOLIO_MCP_PATH"] == "/mcp"
    assert config["env"]["BETFOLIO_PUBLIC_BASE_URL"] == "https://betfolio-test.fly.dev"
    assert config["env"]["BETFOLIO_CORS_ORIGINS"] == ("http://localhost:6274,http://127.0.0.1:6274")


def test_dockerignore_excludes_local_state_and_planning_context() -> None:
    dockerignore = (ROOT / ".dockerignore").read_text().splitlines()

    assert ".betfolio/" in dockerignore
    assert ".venv/" in dockerignore
    assert "openspec/" in dockerignore
    assert "PRD.md" in dockerignore
    assert "waves.md" in dockerignore
