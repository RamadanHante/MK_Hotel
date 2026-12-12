import os
import uuid

import pytest

# Tests ALWAYS use their own database, which they wipe.
TEST_URL = os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg://mkhotel:devpass@localhost:5432/mkhotel_test")
if "test" not in TEST_URL.rsplit("/", 1)[-1]:
    raise RuntimeError("TEST_DATABASE_URL must point at a database with 'test' in its name")
os.environ["DATABASE_URL"] = TEST_URL
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-123456"
os.environ["CORS_ORIGINS"] = "http://localhost:5173"
os.environ["COOKIE_SECURE"] = "false"
os.environ["FRONTEND_DIST"] = ""
os.environ["RESET_APPROVAL_ON_EDIT"] = "true"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.api import auth as auth_api  # noqa: E402
from app.core.config import BACKEND_DIR  # noqa: E402
from app.database.seed import seed  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402

PASSWORDS = {"MKHotelA": "MKHotel2250", "MKHotelB": "12345678u1",
             "MKHotelC": "12345678u2", "MKHotelD": "12345678u3"}
HEADERS = {"X-Requested-With": "mk-hotel"}


@pytest.fixture(scope="session", autouse=True)
def schema():
    os.chdir(BACKEND_DIR)
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def clean(schema):
    with engine.begin() as c:
        c.execute(text("TRUNCATE users, user_sessions, food_items, food_categories, order_counter, "
                       "orders, order_combinations, order_items, approvals, audit_logs, "
                       "idempotency_keys RESTART IDENTITY CASCADE"))
    with SessionLocal() as db:
        seed(db)
    auth_api._failures.clear()


@pytest.fixture
def client_for():
    """One TestClient shares one event loop; each user gets their own cookie jar."""
    with TestClient(app, headers=HEADERS) as root:
        def make(username=None):
            c = TestClient(app, headers=HEADERS)
            c.portal = root.portal
            if username:
                r = c.post("/api/auth/login", json={"username": username, "password": PASSWORDS[username]})
                assert r.status_code == 200, r.text
            return c
        yield make


@pytest.fixture
def users(client_for):
    return {k: client_for(f"MKHotel{k}") for k in "ABCD"}


@pytest.fixture
def food(users):
    return {f["name"]: f["id"] for f in users["A"].get("/api/foods").json()}


def body(food, *combos):
    return {"combinations": [{"items": [{"food_id": food[n], "quantity": q} for n, q in c]}
                             for c in combos]}


def new_order(client, food, *combos, key=None):
    combos = combos or ([("Fool", 1)],)
    return client.post("/api/orders", json=body(food, *combos),
                       headers={"Idempotency-Key": key or str(uuid.uuid4())})


def age_order(order_id, minutes):
    with engine.begin() as c:
        c.execute(text("UPDATE orders SET created_at = now() - make_interval(secs => :s) WHERE id = :i"),
                  {"s": minutes * 60, "i": order_id})
