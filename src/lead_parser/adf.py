"""Parse ADF/XML (Auto-lead Data Format) documents.

ADF is the XML format listing sites and OEM programs use to send sales leads
to dealerships. One <adf> document can hold several <prospect> leads.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from typing import Optional

from .models import Customer, Lead, Vehicle
from .normalize import (
    clean_text,
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_vin,
    parse_int,
    parse_price,
)


class ADFParseError(ValueError):
    """Raised when a document is not valid ADF."""


def _text(node: Optional[ET.Element], path: str) -> str:
    if node is None:
        return ""
    found = node.find(path)
    return clean_text(found.text) if found is not None else ""


def _name_part(contact: Optional[ET.Element], part: str) -> str:
    if contact is None:
        return ""
    for name in contact.findall("name"):
        if name.get("part", "").lower() == part:
            return normalize_name(name.text)
    return ""


def _parse_vehicle(node: ET.Element, warnings: list[str]) -> Vehicle:
    raw_vin = _text(node, "vin")
    vin = normalize_vin(raw_vin)
    if raw_vin and not vin:
        warnings.append(f"Invalid VIN dropped: {raw_vin!r}")
    price = None
    for price_node in node.findall("price"):
        price = parse_price(price_node.text)
        if price is not None:
            break
    return Vehicle(
        interest=(node.get("interest") or "buy").lower(),
        status=(node.get("status") or "new").lower(),
        year=parse_int(_text(node, "year")),
        make=_text(node, "make"),
        model=_text(node, "model"),
        trim=_text(node, "trim"),
        vin=vin,
        stock=_text(node, "stock"),
        price=price,
        odometer=parse_int(_text(node, "odometer")),
    )


def _parse_customer(node: Optional[ET.Element], warnings: list[str]) -> Customer:
    contact = node.find("contact") if node is not None else None
    customer = Customer(
        first_name=_name_part(contact, "first"),
        last_name=_name_part(contact, "last"),
    )
    if contact is None:
        warnings.append("Lead has no customer contact block")
        return customer

    # Some providers send one <name part="full">.
    if not customer.first_name and not customer.last_name:
        full = _name_part(contact, "full") or normalize_name(_text(contact, "name"))
        first, _, last = full.partition(" ")
        customer.first_name, customer.last_name = first, last

    raw_email = _text(contact, "email")
    customer.email = normalize_email(raw_email)
    if raw_email and not customer.email:
        warnings.append(f"Invalid email dropped: {raw_email!r}")

    # Prefer a voice/cell number, but take any phone if that is all there is.
    phones = contact.findall("phone")
    phones.sort(key=lambda p: (p.get("type") or "voice").lower() not in ("voice", "cellphone"))
    for phone in phones:
        customer.phone = normalize_phone(phone.text)
        if customer.phone:
            break
    if phones and not customer.phone:
        warnings.append("No valid phone number found")

    address = contact.find("address")
    if address is not None:
        street = address.find("street[@line='1']")
        if street is None:
            street = address.find("street")
        customer.street = clean_text(street.text) if street is not None else ""
        customer.city = _text(address, "city")
        customer.state = _text(address, "regioncode").upper()
        customer.postal_code = _text(address, "postalcode")
    return customer


def _parse_prospect(node: ET.Element) -> Lead:
    warnings: list[str] = []
    lead = Lead(
        request_date=_text(node, "requestdate"),
        source=_text(node, "provider/name"),
        dealer=_text(node, "vendor/vendorname"),
        comments=_text(node, "customer/comments"),
        warnings=warnings,
    )
    lead.customer = _parse_customer(node.find("customer"), warnings)
    for vehicle_node in node.findall("vehicle"):
        vehicle = _parse_vehicle(vehicle_node, warnings)
        if vehicle.interest in ("trade-in", "sell"):
            lead.trade_ins.append(vehicle)
        else:
            lead.vehicles.append(vehicle)
    if not lead.vehicles:
        warnings.append("Lead has no vehicle of interest")
    if not lead.is_contactable:
        warnings.append("Lead has no valid email or phone")
    return lead


def parse_adf(xml_text: str) -> list[Lead]:
    """Parse an ADF/XML document and return one Lead per <prospect>."""
    # Leads come from outside the dealership, so refuse DTDs and entities
    # rather than let a crafted document expand them.
    if re.search(r"<!(DOCTYPE|ENTITY)", xml_text, re.IGNORECASE):
        raise ADFParseError("DTDs and entities are not allowed in leads")
    # Strip the <?adf version="1.0"?> processing instruction some senders use.
    xml_text = re.sub(r"<\?adf[^>]*\?>", "", xml_text, flags=re.IGNORECASE).strip()
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ADFParseError(f"Not well-formed XML: {exc}") from exc
    if root.tag.lower() != "adf":
        raise ADFParseError(f"Root element is <{root.tag}>, expected <adf>")
    prospects = root.findall("prospect")
    if not prospects:
        raise ADFParseError("ADF document has no <prospect> elements")
    return [_parse_prospect(p) for p in prospects]
