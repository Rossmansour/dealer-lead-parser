# dealer-lead-parser

![tests](https://github.com/Rossmansour/dealer-lead-parser/actions/workflows/tests.yml/badge.svg)

Turns **ADF/XML dealership sales leads** into clean JSON or CSV.

When a shopper asks about a car on a listing site or a manufacturer's website, the lead usually reaches the dealership as an email holding an ADF (Auto-lead Data Format) XML document. The data inside is messy: names in ALL CAPS, phone numbers in every format, bad emails, the same shopper sending the request on three sites. This tool reads those leads, cleans them up, flags problems, and outputs data a CRM can use.

Pure Python standard library, no dependencies.

## What it does

- **Parses ADF/XML**: one or many `<prospect>` leads per document, vehicles of interest, trade-ins, customer contact, address, comments, lead source and dealer.
- **Reads lead emails (.eml)**: finds the ADF block in the text body, the HTML body (even when the XML is HTML-escaped), or an `.xml` attachment, and returns each lead once.
- **Cleans the data**:
  - Phones become `+1XXXXXXXXXX` (handles `(408) 555-0142`, `408.555.0142`, `1-408-555-0142 ext 12`).
  - Emails are lowercased and validated.
  - VINs are uppercased and shape-checked (17 characters, no I/O/Q).
  - `JANE DOE` becomes `Jane Doe`; mixed-case names like `McDonald` are left alone.
  - `$26,995` becomes `26995.0`.
- **Never crashes on bad values**: invalid fields are dropped and listed in `warnings`, so one bad phone number doesn't lose the lead.
- **Flags duplicates**: leads from the same person (matched on email or phone) are marked, so each copy doesn't go to a different salesperson.
- **Safe with outside input**: rejects XML with DTDs/entities, which blocks entity-expansion attacks.

## Quick start

```bash
git clone https://github.com/Rossmansour/dealer-lead-parser.git
cd dealer-lead-parser
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

lead-parser samples/single_lead.xml                    # JSON to the screen
lead-parser samples/*.xml samples/*.eml --format csv   # CSV, many files
lead-parser samples/lead_email.eml -o leads.json       # write to a file
```

Example CSV output:

```
first_name,last_name,email,phone,status,year,make,model,has_trade_in,warnings
Carlos,Rivera,,+16505550199,new,2027,Toyota,RAV4,no,
Carlos,Rivera,carlos.rivera@example.com,+16505550199,new,2027,Toyota,RAV4,no,Possible duplicate of lead #1
Jane,Doe,jane.doe@example.com,+14085550142,used,2021,Mazda,CX-5,yes,
```

## Use it as a library

```python
from lead_parser import parse_adf, extract_from_email, find_duplicates

leads = parse_adf(open("samples/single_lead.xml").read())
lead = leads[0]
print(lead.customer.full_name, lead.customer.phone)   # Jane Doe +14085550142
print(lead.vehicles[0].model, lead.trade_ins[0].make) # CX-5 Honda
print(lead.warnings)                                   # []
```

## Project layout

```
src/lead_parser/
  adf.py        ADF/XML parsing
  extract.py    finding ADF inside emails
  normalize.py  phone, email, VIN, name and price cleanup
  export.py     JSON/CSV output and duplicate detection
  models.py     Lead, Customer and Vehicle dataclasses
  cli.py        the lead-parser command
tests/          pytest suite (37 tests)
samples/        example leads and a lead email
```

## Running tests

```bash
pytest -q
```

Tests run automatically on every push with GitHub Actions on Python 3.10, 3.12 and 3.13.

## About

I built this from my experience on the dealership side, where internet leads drive a large share of sales and messy lead data costs real deals. All sample data is made up.
