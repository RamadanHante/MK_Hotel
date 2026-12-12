from datetime import datetime, timezone
from decimal import Decimal


def iso(value: datetime | None) -> str | None:
    return value.astimezone(timezone.utc).isoformat() if value else None


def money(value) -> float:
    return float(Decimal(value or 0).quantize(Decimal("0.01")))


def label(number: int) -> str:
    return f"AJAJA {number}"
