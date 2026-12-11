from .db import now_str


def log(db, user, action, order_id=None, details=""):
    db.execute(
        "INSERT INTO activities(at,user_id,user_name,action,order_id,details) VALUES(?,?,?,?,?,?)",
        (now_str(), user["id"], user["display_name"], action, order_id, details))
