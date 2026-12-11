import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
from fastapi.testclient import TestClient
from app.main import app
import re

with TestClient(app) as c:
    creds = dict(l.split(": ") for l in open("initial_credentials.txt").read().split("\n") if l)
    def login(u):
        r = c.post("/auth/login", json={"username": u, "password": creds[u]}); assert r.status_code == 200, r.text
        return {"Authorization": "Bearer " + r.json()["token"]}
    u1, u2, adm = login("user1"), login("user2"), login("admin")
    assert c.post("/auth/login", json={"username": "user1", "password": "x"}).status_code == 401
    foods = c.get("/foods", headers=u1).json(); assert len(foods) == 27
    f = {x["name"]: x["id"] for x in foods}
    body = {"client_uuid": "abc", "combos": [
        {"items": [{"food_id": f["Pasta b Ataklt"], "qty": 2}, {"food_id": f["Pasta b Sugo"], "qty": 1}]},
        {"items": [{"food_id": f["Fool"], "qty": 3}, {"food_id": f["Aynet"], "qty": 1}]},
        {"items": [{"food_id": f["Aynet"], "qty": 2}, {"food_id": f["Fool"], "qty": 1}]}]}
    o = c.post("/orders", json=body, headers=u1).json()
    assert o["id"] == 1 and o["total"] == 1190 and len(o["combos"]) == 3, o
    assert c.post("/orders", json=body, headers=u1).json()["id"] == 1  # dedup
    assert len(c.get("/orders", headers=u2).json()) == 1
    a = c.post("/orders/1/approve", headers=u2); assert a.json()["approved_by_name"] == "User 2"
    assert c.post("/orders/1/approve", headers=u1).status_code == 409
    assert c.put("/orders/1", json=body, headers=u1).status_code == 403
    # price change must not affect old orders
    c.put(f"/foods/{f['Fool']}", json={"name": "Fool", "price": 200, "category": "Traditional Food", "active": True}, headers=adm)
    assert c.get("/orders/1", headers=u1).json()["total"] == 1190
    assert c.get("/foods", headers=u1).status_code == 200
    assert c.put(f"/foods/{f['Fool']}", json={"name": "Fool", "price": 1, "category": "x"}, headers=u1).status_code == 403
    assert c.put("/orders/1", json=body, headers=adm).json()["total"] == 1190  # keeps old price
    o2 = c.post("/orders", json={"combos": [{"items": [{"food_id": f["Buna"], "qty": 2}]}]}, headers=u1).json()
    assert o2["id"] == 2 and o2["total"] == 60
    assert c.put("/orders/2", json={"combos": [{"items": [{"food_id": f["Fool"], "qty": 1}]}]}, headers=u2).json()["total"] == 200
    # delete rule
    from app.db import connect
    d = connect(); d.execute("UPDATE orders SET created_at='2020-01-01T00:00:00Z' WHERE id=2"); d.commit(); d.close()
    assert c.delete("/orders/2", headers=u1).status_code == 403
    assert c.delete("/orders/2", headers=adm).status_code == 200
    assert len(c.get("/orders", headers=u1).json()) == 1
    assert len(c.get("/orders?include_deleted=true", headers=adm).json()) == 2
    assert c.post("/orders/2/restore", headers=adm).status_code == 200
    assert c.get("/reports/overview", headers=u1).status_code == 403
    print(c.get("/reports/overview", headers=adm).json())
    print(c.get("/reports/foods", headers=adm).json()[:2], c.get("/reports/orders", headers=adm).json())
    print(len(c.get("/activities?q=approved", headers=adm).json()), "activity rows for 'approved'")
    with c.websocket_connect("/ws?token=" + adm["Authorization"][7:]) as ws:
        c.post("/orders/1/unapprove", headers=adm)
        print("ws:", ws.receive_json())
    o3 = c.post("/orders", json={"combos": [{"items": [{"food_id": f["Buna"], "qty": 1}]}]}, headers=u1).json()
    assert o3["id"] == 3
print("ALL OK")
