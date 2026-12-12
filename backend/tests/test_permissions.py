import pytest

from tests.conftest import age_order, body, new_order


def edit(client, food, order, version=None):
    return client.put(f"/api/orders/{order['id']}",
                      json={**body(food, [("Buna", 2)]), "version": version or order["version"]})


def remove(client, order, version=None):
    return client.request("DELETE", f"/api/orders/{order['id']}",
                          json={"version": version or order["version"]})


def test_owner_within_30_minutes(users, food):
    order = new_order(users["B"], food).json()
    age_order(order["id"], 29)
    r = edit(users["B"], food, order)
    assert r.status_code == 200 and r.json()["number"] == order["number"]
    assert r.json()["creator"] == "MKHotelB"
    assert remove(users["B"], r.json()).status_code == 200


def test_other_user_cannot_edit_or_delete(users, food):
    order = new_order(users["B"], food).json()
    assert edit(users["C"], food, order).status_code == 403
    assert remove(users["C"], order).status_code == 403


def test_owner_after_30_minutes(users, food):
    order = new_order(users["B"], food).json()
    age_order(order["id"], 31)
    for r in (edit(users["B"], food, order), remove(users["B"], order)):
        assert r.status_code == 403 and "30-minute" in r.json()["message"]
    assert users["B"].get(f"/api/orders/{order['id']}").json()["can_edit"] is False


def test_admin_has_no_time_limit(users, food):
    order = new_order(users["B"], food).json()
    age_order(order["id"], 10_000)
    r = edit(users["A"], food, order)
    assert r.status_code == 200
    assert remove(users["A"], r.json()).status_code == 200


def test_stale_version_is_a_conflict(users, food):
    order = new_order(users["B"], food).json()
    assert edit(users["B"], food, order).status_code == 200
    assert edit(users["A"], food, order).status_code == 409
    assert remove(users["A"], order).status_code == 409
    assert users["C"].post(f"/api/orders/{order['id']}/approve?version=1").status_code == 409


def test_approvals_recorded_once_per_user_and_reset_by_edit(users, food):
    order = new_order(users["B"], food).json()
    for k in "ABCDC":
        r = users[k].post(f"/api/orders/{order['id']}/approve")
        assert r.status_code == 200
    data = r.json()
    assert data["status"] == "approved"
    assert [a["username"] for a in data["approvals"]] == ["MKHotelA", "MKHotelB", "MKHotelC", "MKHotelD"]
    assert all(a["approved_at"] for a in data["approvals"])
    edited = edit(users["B"], food, data).json()
    assert edited["status"] == "pending" and edited["approvals"] == []


@pytest.mark.parametrize("method,url", [
    ("GET", "/api/admin/dashboard"), ("GET", "/api/admin/reports/sales"),
    ("GET", "/api/admin/reports/foods"), ("GET", "/api/admin/activities"),
    ("GET", "/api/admin/audit-logs"), ("GET", "/api/admin/users"),
    ("PUT", "/api/admin/users/1"), ("POST", "/api/foods"),
    ("PUT", "/api/foods/1"), ("DELETE", "/api/foods/1")])
def test_normal_users_cannot_reach_admin_endpoints(users, method, url):
    r = users["B"].request(method, url, json={"name": "x", "price": 1})
    assert r.status_code == 403
