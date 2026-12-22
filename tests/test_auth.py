import base64
import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from docassist.api import main
from docassist.api.auth import AuthConfig, get_auth_config, get_users
from docassist.auth.passwords import hash_password, verify_password
from docassist.auth.tokens import TokenError, create_access_token, decode_access_token
from docassist.auth.users import UserExistsError, UserRepository

SECRET = "x" * 40
PASSWORD = "correct-horse-battery"


def _repo() -> UserRepository:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    return UserRepository(engine)


def test_password_hash_roundtrip():
    hashed = hash_password(PASSWORD)
    assert PASSWORD not in hashed
    assert verify_password(PASSWORD, hashed)
    assert not verify_password("wrong-password!!", hashed)


def test_token_roundtrip():
    assert decode_access_token(create_access_token(7, SECRET, 5), SECRET) == 7


def test_expired_token_is_rejected():
    with pytest.raises(TokenError):
        decode_access_token(create_access_token(7, SECRET, -1), SECRET)


def test_token_signed_with_another_secret_is_rejected():
    with pytest.raises(TokenError):
        decode_access_token(create_access_token(7, "y" * 40, 5), SECRET)


def test_unsigned_alg_none_token_is_rejected():
    def part(data: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()

    forged = f"{part({'alg': 'none', 'typ': 'JWT'})}.{part({'sub': '1', 'exp': 9999999999})}."
    with pytest.raises(TokenError):
        decode_access_token(forged, SECRET)


def test_short_secret_is_refused():
    with pytest.raises(ValueError):
        create_access_token(1, "short", 5)


def test_create_and_authenticate():
    repo = _repo()
    user = repo.create("Alice", PASSWORD, "editor")
    assert user.username == "alice"
    assert repo.authenticate("alice", PASSWORD) == user
    assert repo.authenticate("alice", "wrong-password!!") is None
    assert repo.authenticate("nobody", PASSWORD) is None


@pytest.mark.parametrize(
    ("password", "role", "match"),
    [("short", "viewer", "at least"), (PASSWORD, "superuser", "role")],
)
def test_invalid_users_are_rejected(password, role, match):
    with pytest.raises(ValueError, match=match):
        _repo().create("bob", password, role)


def test_duplicate_username_is_rejected():
    repo = _repo()
    repo.create("alice", PASSWORD, "viewer")
    with pytest.raises(ValueError, match="already exists"):
        repo.create("ALICE", PASSWORD, "viewer")


@pytest.fixture
def api():
    repo = _repo()
    repo.create("alice", PASSWORD, "viewer")
    main.app.dependency_overrides[get_users] = lambda: repo
    main.app.dependency_overrides[get_auth_config] = lambda: AuthConfig(SECRET, 5)
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def _login(api, password: str = PASSWORD):
    return api.post("/auth/login", data={"username": "alice", "password": password})


def test_login_and_me(api):
    token = _login(api).json()["access_token"]
    me = api.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json() == {"id": 1, "username": "alice", "role": "viewer"}


def test_wrong_password_gives_401(api):
    assert _login(api, "wrong-password!!").status_code == 401


def test_no_token_gives_401(api):
    assert api.get("/documents").status_code == 401


def test_viewer_cannot_upload(api):
    token = _login(api).json()["access_token"]
    response = api.post(
        "/documents",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("a.pdf", b"%PDF-x", "application/pdf")},
    )
    assert response.status_code == 403


def test_duplicate_username_raises_user_exists():
    repo = _repo()
    repo.create("carol", "correct-horse-battery", "editor")
    with pytest.raises(UserExistsError):
        repo.create("CAROL", "another-long-password", "editor")
