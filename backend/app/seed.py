import secrets

from .security import hash_password

CATS = ["Pasta", "Firfir", "Traditional Food", "Other Food", "Drinks", "Additional Items"]

FOODS = [
    ("Pasta b Ataklt", 120, 0), ("Pasta b Sugo", 130, 0), ("Pasta b Enkulal", 130, 0),
    ("Pasta b Timatim", 130, 0), ("Pasta Special", 160, 0),
    ("Aynet", 100, 2), ("Enkulal Firfir", 150, 1), ("Enkulal Sils", 150, 3),
    ("Normal Firfir 1/2", 100, 1), ("Normal Firfir 1", 170, 1),
    ("Special Firfir 1/2", 150, 1), ("Special Firfir 1", 200, 1),
    ("Hawasuma", 180, 2), ("Special Ruz", 160, 2), ("Timatim b Enkulal", 150, 3),
    ("Timatim Lablab", 130, 3), ("Avocado", 150, 3), ("Gomen", 130, 2), ("Fool", 130, 2),
    ("Dabo", 15, 5), ("Bishaan 1/2", 35, 4), ("Bishaan 1", 40, 4), ("Bishaan 2", 60, 4),
    ("Laslasa", 50, 5), ("Aannan", 40, 4), ("Buna", 30, 4), ("Shaayii", 10, 4),
]


def seed(db):
    accounts = [
        ("MKHotelA", "Admin", "admin", "MKHotel2250"),
        ("MKHotelB", "User 1", "user", "12345678u1"),
        ("MKHotelC", "User 2", "user", "12345678u2"),
        ("MKHotelD", "User 3", "user", "12345678u3"),
    ]
    lines = []
    for username, name, role, pw in accounts:
        row = db.execute("SELECT id FROM users WHERE LOWER(username)=LOWER(?)", (username,)).fetchone()
        if not row:
            db.execute("INSERT INTO users(username,display_name,role,password_hash) VALUES(?,?,?,?)",
                       (username, name, role, hash_password(pw)))
        else:
            db.execute("UPDATE users SET display_name=?, role=?, password_hash=? WHERE id=?",
                       (name, role, hash_password(pw), row["id"]))
        lines.append(f"{username} ({role}): {pw}")

    with open("initial_credentials.txt", "w") as f:
        f.write("\n".join(lines) + "\n")

    if db.execute("SELECT COUNT(*) FROM foods").fetchone()[0] == 0:
        for name, price, cat in FOODS:
            db.execute("INSERT INTO foods(name,price,category) VALUES(?,?,?)", (name, price, CATS[cat]))
