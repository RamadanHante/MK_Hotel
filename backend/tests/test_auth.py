import pytest
from sqlalchemy import text

from app.database.seed import seed
from app.database.session import SessionLocal, engine
from tests.conftest import PASSWORDS


@pytest.mark.parametrize("username,role", [("MKHotelA", "admin"), ("MKHotelB", "user"),
                                           ("MKHotelC", "user"), ("MKHotelD", "user")])
def test_all_four_accounts_log_in(client_for, username, role):
    c = client_for(username)
    assert c.get("/api/auth/me").json()["role"] == role


def test_wrong_password_and_unknown_user(client_for):
    c = client_for()
    for name in ("MKHotelB", "nobody"):
        r = c.post("/api/auth/login", json={"username": name, "password": "wrong"})
        assert r.status_code == 401 and r.json()["code"] == "bad_credentials"


def test_login_rate_limit(client_for):
    c = client_for()
    codes = [c.post("/api/auth/login", json={"username": "MKHotelB", "password": "x"}).status_code
             for _ in range(10)]
    assert codes[-1] == 429


def test_protected_endpoints_need_login(client_for):
    c = client_for()
    for url in ("/api/orders", "/api/foods", "/api/auth/me", "/api/admin/dashboard"):
        assert c.get(url).status_code == 401


def test_logout_revokes_session(client_for):
    c = client_for("MKHotelB")
    token = c.cookies["mk_session"]
    assert c.post("/api/auth/logout").status_code == 200
    c.cookies.set("mk_session", token)
    assert c.get("/api/auth/me").status_code == 401


def test_inactive_account(users, client_for):
    b_id = users["A"].get("/api/admin/users").json()[1]["id"]
    assert users["A"].put(f"/api/admin/users/{b_id}", json={"is_active": False}).status_code == 200
    assert users["B"].get("/api/auth/me").status_code == 401
    r = client_for().post("/api/auth/login", json={"username": "MKHotelB", "password": PASSWORDS["MKHotelB"]})
    assert r.json()["code"] == "inactive_account"


def test_passwords_hashed_and_seed_does_not_reset(users, client_for):
    r = users["B"].post("/api/auth/change-password",
                        json={"current_password": PASSWORDS["MKHotelB"], "new_password": "brand-new-pass"})
    assert r.status_code == 200
    with SessionLocal() as db:
        seed(db)
    with engine.connect() as c:
        rows = c.execute(text("SELECT password_hash FROM users")).scalars().all()
    assert len(rows) == 4 and all(h.startswith("$argon2") for h in rows)
    ok = client_for().post("/api/auth/login", json={"username": "MKHotelB", "password": "brand-new-pass"})
    assert ok.status_code == 200


def test_requests_without_csrf_header_are_blocked(users):
    r = users["B"].post("/api/auth/logout", headers={"X-Requested-With": ""})
    assert r.status_code == 403


def test_large_request_rejected(users):
    r = users["B"].post("/api/orders", content=b"x" * 70_000)
    assert r.status_code == 413
