import pytest

from lead_parser.normalize import (
    normalize_email,
    normalize_name,
    normalize_phone,
    normalize_vin,
    parse_price,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("(408) 555-0142", "+14085550142"),
        ("408.555.0142", "+14085550142"),
        ("1-408-555-0142", "+14085550142"),
        ("+1 408 555 0142", "+14085550142"),
        ("408-555-0142 ext 12", "+14085550142"),
        ("555-0142", ""),  # too short
        ("(108) 555-0142", ""),  # area code can't start with 1
        ("", ""),
        (None, ""),
    ],
)
def test_normalize_phone(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        (" Jane.Doe@Example.COM ", "jane.doe@example.com"),
        ("no-at-sign.com", ""),
        ("a@b", ""),
        (None, ""),
    ],
)
def test_normalize_email(raw, expected):
    assert normalize_email(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("1hgcm82633a004352", "1HGCM82633A004352"),
        ("1HGCM 8263 3A004352", "1HGCM82633A004352"),
        ("1HGCM82633A00435", ""),  # 16 characters
        ("1HGCM82633A00435I", ""),  # I is never used in VINs
    ],
)
def test_normalize_vin(raw, expected):
    assert normalize_vin(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("JOHN", "John"),
        ("mary ann", "Mary Ann"),
        ("McDonald", "McDonald"),  # mixed case is left alone
    ],
)
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


def test_parse_price():
    assert parse_price("$26,995.00") == 26995.0
    assert parse_price("call for price") is None
    assert parse_price("0") is None
