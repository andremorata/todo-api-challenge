import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def db_file(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    monkeypatch.setenv("DB_PATH", str(path))
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path / "uploads"))

    from app.config import get_settings
    get_settings.cache_clear()

    yield str(path)

    get_settings.cache_clear()


@pytest.fixture
def client(db_file):
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    from app.config import get_settings
    return {"X-API-Key": get_settings().api_key}
