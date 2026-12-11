from typing import Optional

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    username: str = Field(max_length=50)
    password: str = Field(max_length=200)


class ItemIn(BaseModel):
    food_id: int
    qty: int = Field(ge=1, le=99)


class ComboIn(BaseModel):
    items: list[ItemIn] = Field(min_length=1, max_length=40)


class OrderIn(BaseModel):
    client_uuid: Optional[str] = Field(default=None, max_length=80)
    created_at: Optional[str] = None
    combos: list[ComboIn] = Field(min_length=1, max_length=50)


class FoodIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    price: float = Field(ge=0, le=1_000_000)
    category: str = Field(min_length=1, max_length=40)
    active: bool = True
