import pytest
from starlette.websockets import WebSocketDisconnect

from tests.conftest import body, new_order


def test_reports_exclude_deleted_orders(users, food):
    a = new_order(users["B"], food, [("Fool", 2)]).json()          # 260
    new_order(users["C"], food, [("Buna", 3), ("Fool", 1)])          # 220
    gone = new_order(users["C"], food, [("Aynet", 5)]).json()        # 500, deleted
    users["D"].post(f"/api/orders/{a['id']}/approve")
    users["A"].request("DELETE", f"/api/orders/{gone['id']}", json={"version": 1})

    dash = users["A"].get("/api/admin/dashboard").json()
    assert (dash["total_orders"], dash["pending_orders"], dash["approved_orders"]) == (2, 1, 1)
    assert (dash["total_sales"], dash["items_sold"], dash["active_users"]) == (480, 6, 4)
    assert (dash["deleted_orders"], dash["deleted_value"]) == (1, 500)

    sales = users["A"].get("/api/admin/reports/sales").json()
    for period in ("daily", "weekly", "monthly"):
        assert sum(r["sales"] for r in sales[period]) == 480
    assert {u["username"]: u["orders"] for u in sales["by_user"]} == {"MKHotelB": 1, "MKHotelC": 1}
    foods = users["A"].get("/api/admin/reports/foods").json()
    assert {(f["name"], f["quantity"], f["sales"]) for f in foods} == {("Fool", 3, 390), ("Buna", 3, 90)}

    actions = [x["action"] for x in users["A"].get("/api/admin/activities").json()["items"]]
    assert actions[:2] == ["order.deleted", "order.approved"]
    log = users["A"].get("/api/admin/audit-logs?action=order.deleted").json()["items"][0]
    assert log["username"] == "MKHotelA" and log["previous_data"]["total"] == 500


def test_admin_manages_menu_and_passwords(users, client_for):
    a = users["A"]
    r = a.post("/api/foods", json={"name": "Shiro", "price": 90, "category": "Food"})
    assert r.status_code == 201
    assert a.post("/api/foods", json={"name": "shiro", "price": 90}).status_code == 409
    for price in (0, -5, 0.001):
        assert a.post("/api/foods", json={"name": "Bad", "price": price}).status_code == 422
    c_id = a.get("/api/admin/users").json()[2]["id"]
    assert a.put(f"/api/admin/users/{c_id}", json={"new_password": "another-secret"}).status_code == 200
    assert users["C"].get("/api/auth/me").status_code == 401
    ok = client_for().post("/api/auth/login", json={"username": "MKHotelC", "password": "another-secret"})
    assert ok.status_code == 200


def test_websocket_events_reach_other_users(users, food):
    with users["C"].websocket_connect("/api/ws") as ws:
        assert ws.receive_json()["type"] == "connected"
        order = new_order(users["B"], food).json()
        assert ws.receive_json() == {"type": "order.created", "id": order["id"], "sender": "MKHotelB"}
        users["D"].post(f"/api/orders/{order['id']}/approve")
        assert ws.receive_json()["type"] == "order.approved"
        fresh = users["B"].get(f"/api/orders/{order['id']}").json()
        users["B"].put(f"/api/orders/{order['id']}",
                       json={**body(food, [("Buna", 1)]), "version": fresh["version"]})
        assert ws.receive_json()["type"] == "order.updated"
        users["A"].request("DELETE", f"/api/orders/{order['id']}", json={"version": fresh["version"] + 1})
        assert ws.receive_json()["type"] == "order.deleted"
        users["A"].delete(f"/api/foods/{food['Buna']}")
        assert ws.receive_json()["type"] == "menu.updated"


def test_websocket_requires_login_and_known_origin(users, client_for):
    for client, headers in ((client_for(), {}), (users["B"], {"origin": "https://evil.example"})):
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect("/api/ws", headers=headers) as ws:
                ws.receive_json()

