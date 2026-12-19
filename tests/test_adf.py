from pathlib import Path

import pytest

from lead_parser import ADFParseError, parse_adf

SAMPLES = Path(__file__).parent.parent / "samples"


def load(name: str) -> str:
    return (SAMPLES / name).read_text()


def test_single_lead_fields():
    [lead] = parse_adf(load("single_lead.xml"))
    assert lead.request_date == "2026-12-18T14:32:00-08:00"
    assert lead.source == "Example Listings"
    assert lead.dealer == "Example Motors"
    assert lead.comments.startswith("Is this still available?")
    assert lead.warnings == []


def test_customer_is_cleaned():
    [lead] = parse_adf(load("single_lead.xml"))
    c = lead.customer
    assert (c.first_name, c.last_name) == ("Jane", "Doe")
    assert c.email == "jane.doe@example.com"
    assert c.phone == "+14085550142"
    assert (c.city, c.state, c.postal_code) == ("San Jose", "CA", "95112")


def test_vehicle_and_trade_in_are_separated():
    [lead] = parse_adf(load("single_lead.xml"))
    [car] = lead.vehicles
    assert (car.year, car.make, car.model, car.trim) == (2021, "Mazda", "CX-5", "Grand Touring")
    assert car.status == "used"
    assert car.vin == "JM3KFBDM5M0123456"
    assert car.price == 26995.0
    assert car.odometer == 31250
    [trade] = lead.trade_ins
    assert (trade.make, trade.model, trade.odometer) == ("Honda", "Civic", 88000)


def test_multiple_prospects_and_full_name():
    first, second = parse_adf(load("multi_lead.xml"))
    assert first.customer.full_name == "Carlos Rivera"
    assert first.customer.phone == "+16505550199"
    assert first.vehicles[0].interest == "lease"
    assert second.customer.email == "carlos.rivera@example.com"


def test_bad_values_become_warnings_not_crashes():
    xml = """<adf><prospect>
      <vehicle><make>Ford</make><vin>NOT-A-VIN</vin></vehicle>
      <customer><contact><name part="first">Sam</name>
        <email>sam@@example</email><phone>123</phone>
      </contact></customer></prospect></adf>"""
    [lead] = parse_adf(xml)
    assert lead.vehicles[0].vin == ""
    assert lead.customer.email == ""
    assert not lead.is_contactable
    text = " | ".join(lead.warnings)
    assert "Invalid VIN" in text
    assert "Invalid email" in text
    assert "no valid email or phone" in text


def test_missing_vehicle_is_flagged():
    xml = "<adf><prospect><customer><contact><email>a@b.com</email></contact></customer></prospect></adf>"
    [lead] = parse_adf(xml)
    assert "Lead has no vehicle of interest" in lead.warnings


@pytest.mark.parametrize(
    "xml, message",
    [
        ("<adf><prospect>", "Not well-formed"),
        ("<lead><prospect/></lead>", "expected <adf>"),
        ("<adf></adf>", "no <prospect>"),
        ('<!DOCTYPE adf [<!ENTITY x "boom">]><adf><prospect/></adf>', "DTDs"),
    ],
)
def test_invalid_documents_raise(xml, message):
    with pytest.raises(ADFParseError, match=message):
        parse_adf(xml)
