from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import admin_user, current_user
from app.database.session import get_db
from app.models.entities import FoodCategory, FoodItem, User
from app.schemas.api import FoodIn
from app.services import foods as service
from app.websocket.manager import publish

router = APIRouter(prefix="/api", tags=["foods"])


@router.get("/foods")
def list_foods(user: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(FoodItem).order_by(FoodItem.id)
    if user.role != "admin":
        stmt = stmt.where(FoodItem.is_active)
    return [service.serialize(f) for f in db.scalars(stmt).unique()]


@router.get("/categories")
def list_categories(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return list(db.scalars(select(FoodCategory.name).order_by(FoodCategory.name)))


@router.post("/foods", status_code=201)
def add_food(data: FoodIn, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    food = service.save(db, user, None, data)
    publish("menu.updated")
    return service.serialize(food)


@router.put("/foods/{food_id}")
def update_food(food_id: int, data: FoodIn, user: User = Depends(admin_user),
                db: Session = Depends(get_db)):
    food = service.save(db, user, food_id, data)
    publish("menu.updated")
    return service.serialize(food)


@router.delete("/foods/{food_id}")
def deactivate_food(food_id: int, user: User = Depends(admin_user), db: Session = Depends(get_db)):
    food = service.deactivate(db, user, food_id)
    publish("menu.updated")
    return service.serialize(food)
