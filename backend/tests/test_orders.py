import uuid
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import text

from app.database.session import engine
from tests.conftest import body, new_order

SPEC = ([("Pasta b Ataklt", 2), ("Pasta b Sugo", 1)], [("Fool", 3), ("Aynet", 1)],
        [("Aynet", 2), ("Fool", 1)])


def test_menu_has_27_items_with_spec_prices(users):
    menu = users["B"].get("/api/foods").json()
    expected = [120, 130, 130, 130, 160, 100, 150, 150, 100, 170, 150, 200, 180, 160, 150, 130,
                150, 130, 130, 15, 35, 40, 60, 50, 40, 30, 10]
    assert [f["price"] for f in menu] == expected


def test_spec_example_is_one_order_of_1190(users, food):
    r = new_order(users["B"], food, *SPEC)
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["label"] == "AJAJA 1" and order["total"] == 1190
    assert [c["subtotal"] for c in order["combinations"]] == [370, 490, 330]
    assert order["creator"] == "MKHotelB" and order["status"] == "pending"


def test_single_combination_and_repeated_food_is_merged(users, food):
    order = new_order(users["B"], food, [("Buna", 1), ("Buna", 2)]).json()
    assert order["total"] == 90
    assert order["combinations"][0]["items"][0]["quantity"] == 3


def test_invalid_orders_are_rejected_and_use_no_number(users, food):
    b = users["B"]
    head = {"Idempotency-Key": str(uuid.uuid4())}
    bad = [{"combinations": []}, {"combinations": [{"items": []}]}]
    for q in (0, -1, 1.5, "2", 1000):
        bad.append({"combinations": [{"items": [{"food_id": food["Fool"], "quantity": q}]}]})
    bad.append({"combinations": [{"items": [{"food_id": 9999, "quantity": 1}]}]})
    # A browser-supplied price is refused outright.
    bad.append({"combinations": [{"items": [{"food_id": food["Fool"], "quantity": 1, "price": 1}]}]})
    for payload in bad:
        assert b.post("/api/orders", json=payload, headers=head).status_code == 422, payload
    assert new_order(b, food).json()["label"] == "AJAJA 1"


def test_idempotency(users, food):
    key = str(uuid.uuid4())
    first = new_order(users["B"], food, key=key)
    again = new_order(users["B"], food, key=key)
    assert (first.status_code, again.status_code) == (201, 200)
    assert first.json()["id"] == again.json()["id"]
    assert users["B"].get("/api/orders").json()["total"] == 1
    other = new_order(users["B"], food, [("Buna", 1)], key=key)
    assert other.status_code == 409


def test_concurrent_creation_gives_unique_gapless_numbers(users, food):
    clients = [users[k] for k in "ABCD"]
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(lambda i: new_order(clients[i % 4], food), range(40)))
    assert sorted(r.json()["number"] for r in results) == list(range(1, 41))


def test_concurrent_retries_create_one_order(users, food):
    key = str(uuid.uuid4())
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(lambda _: new_order(users["B"], food, key=key), range(8)))
    assert len({r.json()["id"] for r in results}) == 1
    assert sorted(r.status_code for r in results).count(201) == 1


def test_price_change_does_not_alter_old_orders_even_on_edit(users, food):
    old = new_order(users["B"], food, [("Pasta b Ataklt", 1)]).json()
    r = users["A"].put(f"/api/foods/{food['Pasta b Ataklt']}",
                       json={"name": "Pasta b Ataklt", "price": 140, "category": "Pasta"})
    assert r.status_code == 200, r.text
    assert users["B"].get(f"/api/orders/{old['id']}").json()["total"] == 120
    edited = users["B"].put(f"/api/orders/{old['id']}", json={
        **body(food, [("Pasta b Ataklt", 2)], [("Buna", 1)]), "version": old["version"]}).json()
    assert edited["total"] == 270  # 2 x 120 (kept) + 30
    assert new_order(users["B"], food, [("Pasta b Ataklt", 1)]).json()["total"] == 140


def test_deactivated_food(users, food):
    old = new_order(users["B"], food).json()
    assert users["A"].delete(f"/api/foods/{food['Fool']}").status_code == 200
    assert new_order(users["B"], food).status_code == 422
    assert len(users["B"].get("/api/foods").json()) == 26
    edit = users["B"].put(f"/api/orders/{old['id']}",
                          json={**body(food, [("Fool", 2)]), "version": 1})
    assert edit.status_code == 200  # already on the order, keeps its snapshot


def test_deleted_numbers_are_never_reused(users, food):
    order = new_order(users["B"], food).json()
    r = users["B"].request("DELETE", f"/api/orders/{order['id']}", json={"version": 1, "reason": "mistake"})
    assert r.status_code == 200
    assert new_order(users["B"], food).json()["label"] == "AJAJA 2"
    assert users["C"].get(f"/api/orders/{order['id']}").status_code == 404
    deleted = users["A"].get("/api/orders?view=deleted").json()["items"][0]
    assert deleted["deleted_by"] == "MKHotelB" and deleted["delete_reason"] == "mistake"
    assert users["B"].get("/api/orders?view=deleted").status_code == 403


def test_search_and_filters(users, food):
    new_order(users["B"], food)
    second = new_order(users["C"], food).json()
    users["D"].post(f"/api/orders/{second['id']}/approve")
    get = lambda q: [o["number"] for o in users["B"].get(f"/api/orders?view=history&{q}").json()["items"]]
    assert get("number=1") == [1]
    assert get("creator=mkhotelc") == [2]
    assert get("status=approved") == [2]
    assert get("date_from=2020-01-01&date_to=2020-01-02") == []
    assert get("page=2&page_size=1") == [1]


def test_restart_keeps_data(users, food):
    new_order(users["B"], food)
    engine.dispose()
    assert users["C"].get("/api/orders").json()["total"] == 1


def test_audit_log_cannot_be_changed(users, food):
    new_order(users["B"], food)
    for sql in ("UPDATE audit_logs SET action='x'", "DELETE FROM audit_logs"):
        try:
            with engine.begin() as c:
                c.execute(text(sql))
            raise AssertionError("audit log was changed")
        except Exception as exc:
            assert "append-only" in str(exc)
