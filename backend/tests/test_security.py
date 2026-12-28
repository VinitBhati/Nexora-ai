"""Tests for uploaded files, secret keys and debug mode."""
import io
import os
import subprocess
import sys
import pytest
from app import create_app, config
from app.config import Config
from app.extensions import db
from app.models import WorkspaceMember

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture()
def app(tmp_path):
    class SecurityConfig(Config):
        TESTING = True
        SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        UPLOAD_FOLDER = str(tmp_path)

    app = create_app(SecurityConfig)
    yield app
    with app.app_context():
        db.drop_all()


def _register(client, name):
    data = client.post("/api/auth/register", json={
        "name": name, "email": f"{name}@test.io", "password": "password123",
    }).get_json()
    ws = data["workspace"]["id"]
    return data["user"]["id"], ws, {"Authorization": f"Bearer {data['access_token']}", "X-Workspace-Id": str(ws)}


def test_uploaded_file_needs_login_role_and_same_workspace(app):
    client = app.test_client()
    _, ws, owner = _register(client, "owner")
    support_id, _, support = _register(client, "support")
    _, _, stranger = _register(client, "stranger")
    with app.app_context():
        db.session.add(WorkspaceMember(workspace_id=ws, user_id=support_id, role="support_agent"))
        db.session.commit()
    support["X-Workspace-Id"] = str(ws)

    url = client.post("/api/media/upload", headers=owner, data={"file": (io.BytesIO(b"hello"), "a.png")}).get_json()["asset"]["url"]
    assert client.get(url).status_code == 401
    assert client.get(url, headers=support).status_code == 403
    assert client.get(url, headers=stranger).status_code == 404
    ok = client.get(url, headers=owner)
    assert (ok.status_code, ok.data) == (200, b"hello")
    assert client.get(f"/api/media/files/{ws}/not-there.png", headers=owner).status_code == 404


def test_public_or_missing_key_is_replaced_by_a_saved_random_key(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BACKEND_DIR", str(tmp_path))
    for value in ["", *config.PUBLIC_KEYS]:
        monkeypatch.setenv("JWT_SECRET_KEY", value)
        key = config._secret_key("JWT_SECRET_KEY")
        assert len(key) == 64 and key not in config.PUBLIC_KEYS
        assert config._secret_key("JWT_SECRET_KEY") == key  # same key after a restart
    monkeypatch.setenv("JWT_SECRET_KEY", "my-own-long-key")
    assert config._secret_key("JWT_SECRET_KEY") == "my-own-long-key"


def test_env_file_is_read_before_the_settings(tmp_path):
    """Copies config.py next to a sample .env and loads it in a clean Python."""
    (tmp_path / "app").mkdir()
    with open(os.path.join(BACKEND, "app", "config.py"), encoding="utf-8") as f:
        (tmp_path / "app" / "config.py").write_text(f.read(), encoding="utf-8")
    (tmp_path / ".env").write_text("FRONTEND_URL=http://from-env-file\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "FRONTEND_URL"}
    out = subprocess.run([sys.executable, "-c", "from config import Config; print(Config.FRONTEND_URL)"],
                         cwd=tmp_path / "app", env=env, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "http://from-env-file"


def test_debug_is_off_by_default():
    with open(os.path.join(BACKEND, "run.py"), encoding="utf-8") as f:
        code = f.read()
    assert "debug=True" not in code and 'os.getenv("FLASK_DEBUG", "0")' in code
