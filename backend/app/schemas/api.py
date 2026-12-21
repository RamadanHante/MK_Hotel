from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    # Unknown fields (for example a price sent by the browser) are rejected.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


class PasswordChangeIn(Strict):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AdminUserUpdateIn(Strict):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    new_password: str | None = Field(default=None, min_length=8, max_length=128)
    is_active: bool | None = None


class FoodIn(Strict):
    name: str = Field(min_length=1, max_length=100)
    price: float = Field(gt=0, le=1_000_000, allow_inf_nan=False)
    category: str | None = Field(default=None, max_length=60)
    is_active: bool = True


class ItemIn(Strict):
    food_id: int = Field(ge=1, le=2_000_000_000)
    quantity: int = Field(ge=1, le=999, strict=True)


class CombinationIn(Strict):
    items: list[ItemIn] = Field(min_length=1, max_length=50)


class OrderCreateIn(Strict):
    combinations: list[CombinationIn] = Field(min_length=1, max_length=50)


class OrderUpdateIn(OrderCreateIn):
    version: int = Field(ge=1)


class OrderDeleteIn(Strict):
    version: int = Field(ge=1)
    reason: str | None = Field(default=None, max_length=300)


class HistoryPurgeIn(Strict):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)
    confirmation_key: str = Field(default="", max_length=200)
