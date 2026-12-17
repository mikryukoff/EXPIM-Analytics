from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


def iso_day(raw: object) -> object:
    if not isinstance(raw, str) or len(raw) != 10 or raw[4] != "-" or raw[7] != "-":
        raise ValueError("Используйте дату ГГГГ-ММ-ДД.")
    return raw


Day = Annotated[
    date, BeforeValidator(iso_day), Field(ge=date(2000, 1, 1), le=date(2100, 12, 31))
]
Amount = Annotated[int, Field(strict=True, ge=0, le=100_000_000)]


class Period(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start: Day | None = None
    end: Day | None = None

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.start and self.end and self.start > self.end:
            raise ValueError("Проверьте порядок дат.")
        return self


class OperationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    external_id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    date: Day
    product_id: int = Field(strict=True, gt=0, le=2**31 - 1)
    qty: int = Field(strict=True, gt=0, le=10000)
    price_kop: Amount


class ReceiptIn(OperationIn):
    kind: Literal["receipt"]


class SaleIn(OperationIn):
    kind: Literal["sale"]
    marketplace: Literal["Ozon", "Wildberries"]
    commission: Amount = 0
    logistics: Amount = 0
    ads: Amount = 0


class Recorded(BaseModel):
    id: int


class Financials(BaseModel):
    revenue_kop: int
    cogs_kop: int
    expenses_kop: int
    profit_kop: int
    margin: str | None


class Totals(Financials):
    stock_qty: int
    stock_kop: int


class Product(Totals):
    id: int
    name: str


class Market(Financials):
    marketplace: str


class Listing(BaseModel):
    product_id: int
    marketplace: str


class Expenses(BaseModel):
    commission: int
    logistics: int
    ads: int


class Allocation(BaseModel):
    receipt_id: int
    date: date
    qty: int
    price_kop: int
    cost_kop: int


class Receipt(BaseModel):
    id: int
    product_id: int
    date: date
    qty: int
    price_kop: int
    cost_kop: int
    remaining: int
    stock_kop: int


class Sale(Financials, Expenses, Listing):
    id: int
    date: date
    qty: int
    price_kop: int
    allocations: list[Allocation]


class Dashboard(BaseModel):
    totals: Totals
    products: list[Product]
    markets: list[Market]
    listings: list[Listing]
    expenses: Expenses
    sales: list[Sale]
    stock: list[Receipt]
    receipts: list[Receipt]
