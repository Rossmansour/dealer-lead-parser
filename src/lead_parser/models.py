"""Data models for parsed leads."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional


@dataclass
class Vehicle:
    interest: str = "buy"  # buy, lease, sell, trade-in, test-drive
    status: str = "new"  # new or used
    year: Optional[int] = None
    make: str = ""
    model: str = ""
    trim: str = ""
    vin: str = ""
    stock: str = ""
    price: Optional[float] = None
    odometer: Optional[int] = None


@dataclass
class Customer:
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    phone: str = ""
    street: str = ""
    city: str = ""
    state: str = ""
    postal_code: str = ""

    @property
    def full_name(self) -> str:
        return " ".join(p for p in (self.first_name, self.last_name) if p)


@dataclass
class Lead:
    request_date: str = ""
    source: str = ""  # provider, e.g. a listing site
    dealer: str = ""  # vendor, the dealership receiving the lead
    customer: Customer = field(default_factory=Customer)
    vehicles: list[Vehicle] = field(default_factory=list)
    trade_ins: list[Vehicle] = field(default_factory=list)
    comments: str = ""
    warnings: list[str] = field(default_factory=list)

    @property
    def is_contactable(self) -> bool:
        return bool(self.customer.email or self.customer.phone)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["customer"]["full_name"] = self.customer.full_name
        data["is_contactable"] = self.is_contactable
        return data
