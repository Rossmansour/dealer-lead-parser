"""Write parsed leads out as JSON or CSV, and find duplicates."""

from __future__ import annotations

import csv
import io
import json

from .models import Lead

CSV_COLUMNS = [
    "request_date",
    "source",
    "first_name",
    "last_name",
    "email",
    "phone",
    "city",
    "state",
    "postal_code",
    "status",
    "year",
    "make",
    "model",
    "trim",
    "vin",
    "stock",
    "price",
    "has_trade_in",
    "comments",
    "warnings",
]


def to_json(leads: list[Lead]) -> str:
    return json.dumps([lead.to_dict() for lead in leads], indent=2)


def to_csv(leads: list[Lead]) -> str:
    """One row per lead, using the first vehicle of interest."""
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=CSV_COLUMNS, lineterminator="\n")
    writer.writeheader()
    for lead in leads:
        vehicle = lead.vehicles[0] if lead.vehicles else None
        c = lead.customer
        writer.writerow(
            {
                "request_date": lead.request_date,
                "source": lead.source,
                "first_name": c.first_name,
                "last_name": c.last_name,
                "email": c.email,
                "phone": c.phone,
                "city": c.city,
                "state": c.state,
                "postal_code": c.postal_code,
                "status": vehicle.status if vehicle else "",
                "year": vehicle.year if vehicle and vehicle.year else "",
                "make": vehicle.make if vehicle else "",
                "model": vehicle.model if vehicle else "",
                "trim": vehicle.trim if vehicle else "",
                "vin": vehicle.vin if vehicle else "",
                "stock": vehicle.stock if vehicle else "",
                "price": vehicle.price if vehicle and vehicle.price else "",
                "has_trade_in": "yes" if lead.trade_ins else "no",
                "comments": lead.comments,
                "warnings": "; ".join(lead.warnings),
            }
        )
    return out.getvalue()


def find_duplicates(leads: list[Lead]) -> list[tuple[int, int]]:
    """Return (first_index, duplicate_index) pairs for leads from the same
    person, matched on email or phone. Shoppers often submit the same
    request on several sites, and each copy should not go to a new salesperson.
    """
    seen: dict[str, int] = {}
    pairs: list[tuple[int, int]] = []
    for i, lead in enumerate(leads):
        keys = [k for k in (lead.customer.email, lead.customer.phone) if k]
        match = next((seen[k] for k in keys if k in seen), None)
        if match is not None:
            pairs.append((match, i))
        for k in keys:
            seen.setdefault(k, i)
    return pairs
