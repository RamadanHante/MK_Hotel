from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric, String,
    UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

Money = Numeric(12, 2)
TS = DateTime(timezone=True)


def created_column():
    return mapped_column(TS, server_default=func.now(), nullable=False)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10))
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("role IN ('admin','user')", name="ck_users_role"),)


class UserSession(Base):
    __tablename__ = "user_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = created_column()
    expires_at: Mapped[datetime] = mapped_column(TS)
    user: Mapped[User] = relationship(lazy="joined")


class FoodCategory(Base):
    __tablename__ = "food_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60), unique=True)
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = created_column()


class FoodItem(Base):
    __tablename__ = "food_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    price: Mapped[Decimal] = mapped_column(Money)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("food_categories.id"), index=True)
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = created_column()
    category: Mapped[FoodCategory | None] = relationship(lazy="joined")
    __table_args__ = (
        CheckConstraint("price > 0", name="ck_food_price_positive"),
        Index("uq_food_items_name_lower", func.lower(name), unique=True),
    )


class OrderCounter(Base):
    """One row. Locked while an order is created, so numbers are unique and have no gaps."""
    __tablename__ = "order_counter"
    id: Mapped[int] = mapped_column(primary_key=True)
    last_number: Mapped[int] = mapped_column(BigInteger)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    sequential_order_number: Mapped[int] = mapped_column(BigInteger, unique=True)
    creator_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(10), server_default="pending", index=True)
    total_amount: Mapped[Decimal] = mapped_column(Money)
    version: Mapped[int] = mapped_column(Integer, server_default="1")
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now(), index=True)
    updated_at: Mapped[datetime] = created_column()
    deleted_at: Mapped[datetime | None] = mapped_column(TS, index=True)
    deleted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    delete_reason: Mapped[str | None] = mapped_column(String(300))

    creator: Mapped[User] = relationship(foreign_keys=[creator_id], lazy="joined")
    deleted_by: Mapped[User | None] = relationship(foreign_keys=[deleted_by_id], lazy="joined")
    combinations: Mapped[list["OrderCombination"]] = relationship(
        cascade="all, delete-orphan", order_by="OrderCombination.combination_number", lazy="selectin")
    approvals: Mapped[list["Approval"]] = relationship(
        cascade="all, delete-orphan", order_by="Approval.approved_at", lazy="selectin")
    __table_args__ = (
        CheckConstraint("status IN ('pending','approved')", name="ck_orders_status"),
        CheckConstraint("total_amount > 0", name="ck_orders_total_positive"),
    )


class OrderCombination(Base):
    __tablename__ = "order_combinations"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    combination_number: Mapped[int]
    items: Mapped[list["OrderItem"]] = relationship(
        cascade="all, delete-orphan", order_by="OrderItem.id", lazy="selectin")
    __table_args__ = (UniqueConstraint("order_id", "combination_number", name="uq_combination_number"),)


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    combination_id: Mapped[int] = mapped_column(
        ForeignKey("order_combinations.id", ondelete="CASCADE"), index=True)
    food_item_id: Mapped[int] = mapped_column(ForeignKey("food_items.id"), index=True)
    food_name_snapshot: Mapped[str] = mapped_column(String(100))
    unit_price_snapshot: Mapped[Decimal] = mapped_column(Money)
    quantity: Mapped[int]
    subtotal: Mapped[Decimal] = mapped_column(Money)
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_item_quantity_positive"),
        CheckConstraint("subtotal = unit_price_snapshot * quantity", name="ck_item_subtotal"),
    )


class Approval(Base):
    __tablename__ = "approvals"
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    approved_at: Mapped[datetime] = created_column()
    user: Mapped[User] = relationship(lazy="joined")
    __table_args__ = (UniqueConstraint("order_id", "user_id", name="uq_approval_once_per_user"),)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(40), index=True)
    entity_type: Mapped[str] = mapped_column(String(20))
    entity_id: Mapped[int | None]
    previous_data: Mapped[dict | None] = mapped_column(JSONB)
    new_data: Mapped[dict | None] = mapped_column(JSONB)
    meta: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(TS, server_default=func.now(), index=True)
    user: Mapped[User | None] = relationship(lazy="joined")


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    request_hash: Mapped[str] = mapped_column(String(64))
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"))
    created_at: Mapped[datetime] = created_column()
