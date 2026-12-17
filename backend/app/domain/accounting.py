"""Правила общего склада. На входе события одного товара по времени и ID."""

from collections import deque
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal, NamedTuple

CATEGORIES = ("commission", "logistics", "ads")


@dataclass(frozen=True)
class Operation:
    kind: Literal["receipt", "sale"]
    product_id: int
    date: date
    qty: int
    price_kop: int
    external_id: str
    marketplace: str | None = None
    commission: int = 0
    logistics: int = 0
    ads: int = 0

    @property
    def timestamp(self) -> str:
        return self.date.isoformat() + "T00:00:00Z"


class Movement(NamedTuple):
    timestamp: str
    receipt: bool
    id: int
    qty: int


class Shortage(ValueError):
    def __init__(self, sale: Movement, missing: int) -> None:
        day = date.fromisoformat(sale.timestamp[:10])
        super().__init__(
            f"Недостаточно товара для продажи {day:%d.%m.%Y}. "
            f"Не хватает {missing} шт. Проверьте дату и поступления."
        )


def allocate(events: Iterable[Movement]) -> list[tuple[int, int, int]]:
    """Списания (продажа, партия, количество). Будущие партии ещё не в очереди."""
    lots: deque[tuple[int, int]] = deque()
    allocations = []
    for event in events:
        if event.receipt:
            lots.append((event.id, event.qty))
            continue
        needed = event.qty
        while needed:
            if not lots:
                raise Shortage(event, needed)
            batch, available = lots.popleft()
            taken = min(needed, available)
            allocations.append((event.id, batch, taken))
            needed -= taken
            if available > taken:
                lots.appendleft((batch, available - taken))
    return allocations


def margin(profit: int, revenue: int) -> str | None:
    if not revenue:
        return None
    value = Decimal(profit * 100) / revenue
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return str(rounded if rounded else abs(rounded))


def financials(revenue: int, cost: int, expenses: int) -> dict[str, int | str | None]:
    profit = revenue - cost - expenses
    return dict(
        revenue_kop=revenue,
        cogs_kop=cost,
        expenses_kop=expenses,
        profit_kop=profit,
        margin=margin(profit, revenue),
    )
