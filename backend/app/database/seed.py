"""Idempotent initial data: creates only what is missing and never overwrites anything.
Run: python -m app.database.seed"""
from decimal import Decimal

from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.security import hash_password
from app.database.session import SessionLocal
from app.models.entities import FoodCategory, FoodItem, OrderCounter, User

ACCOUNTS = [("MKHotelA", "admin"), ("MKHotelB", "user"), ("MKHotelC", "user"), ("MKHotelD", "user")]

MENU = [
    ("Pasta", [("Pasta b Ataklt", 120), ("Pasta b Sugo", 130), ("Pasta b Enkulal", 130),
               ("Pasta b Timatim", 130), ("Pasta Special", 160)]),
    ("Food", [("Aynet", 100), ("Enkulal Firfir", 150), ("Enkulal Sils", 150),
              ("Normal Firfir 1/2", 100), ("Normal Firfir 1", 170), ("Special Firfir 1/2", 150),
              ("Special Firfir 1", 200), ("Hawasuma", 180), ("Special Ruz", 160),
              ("Timatim b Enkulal", 150), ("Timatim Lablab", 130), ("Avocado", 150),
              ("Gomen", 130), ("Fool", 130), ("Dabo", 15)]),
    ("Drinks", [("Bishaan 1/2", 35), ("Bishaan 1", 40), ("Bishaan 2", 60), ("Laslasa", 50),
                ("Aannan", 40), ("Buna", 30), ("Shaayii", 10)]),
]


def seed(db) -> None:
    settings = get_settings()
    # Two processes starting at once must not seed twice.
    db.execute(select(func.pg_advisory_xact_lock(727274)))
    existing = set(db.scalars(select(User.username)))
    for username, role in ACCOUNTS:
        if username not in existing:
            password = getattr(settings, f"seed_password_{username.lower()}")
            db.add(User(username=username, role=role, password_hash=hash_password(password)))
    if db.get(OrderCounter, 1) is None:
        db.add(OrderCounter(id=1, last_number=0))
    # The menu is loaded once. Later renames and price changes are never touched.
    if not db.scalar(select(func.count(FoodItem.id))):
        for category_name, foods in MENU:
            category = db.scalar(select(FoodCategory).where(FoodCategory.name == category_name))
            if not category:
                category = FoodCategory(name=category_name)
                db.add(category)
                db.flush()
            for name, price in foods:
                db.add(FoodItem(name=name, price=Decimal(price), category_id=category.id))
                db.flush()
    db.commit()


if __name__ == "__main__":
    with SessionLocal() as session:
        seed(session)
    print("Seed complete: accounts, order counter and menu are present.")
