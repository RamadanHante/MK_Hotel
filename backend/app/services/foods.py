from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.entities import FoodCategory, FoodItem, User
from app.schemas.api import FoodIn
from app.services import audit
from app.utils.common import money


def serialize(food: FoodItem) -> dict:
    return {"id": food.id, "name": food.name, "price": money(food.price),
            "category": food.category.name if food.category else None, "is_active": food.is_active}


def _category(db: Session, name: str | None) -> FoodCategory | None:
    if not name:
        return None
    found = db.scalar(select(FoodCategory).where(func.lower(FoodCategory.name) == name.lower()))
    if not found:
        found = FoodCategory(name=name)
        db.add(found)
        db.flush()
    return found


def _price(value: float) -> Decimal:
    price = Decimal(str(value)).quantize(Decimal("0.01"))
    if price <= 0:
        raise AppError(422, "invalid_price", "Price must be more than zero.")
    return price


def save(db: Session, user: User, food_id: int | None, data: FoodIn) -> FoodItem:
    previous = None
    try:
        if food_id is None:
            food = FoodItem()
        else:
            food = db.get(FoodItem, food_id, with_for_update={"of": FoodItem})
            if not food:
                raise AppError(404, "food_not_found", "Food item not found.")
            previous = serialize(food)
        food.name, food.price, food.is_active = data.name, _price(data.price), data.is_active
        food.category = _category(db, data.category)
        food.updated_at = func.now()
        db.add(food)
        db.flush()
        db.refresh(food)
        audit.record(db, user, "food.updated" if previous else "food.created", "food", food.id,
                     previous, serialize(food))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "duplicate_food", "A food or category with this name already exists.")
    return food


def deactivate(db: Session, user: User, food_id: int) -> FoodItem:
    """Foods are never erased: old orders still point at them."""
    food = db.get(FoodItem, food_id, with_for_update={"of": FoodItem})
    if not food:
        raise AppError(404, "food_not_found", "Food item not found.")
    previous = serialize(food)
    food.is_active = False
    food.updated_at = func.now()
    audit.record(db, user, "food.deactivated", "food", food.id, previous, serialize(food))
    db.commit()
    return food
