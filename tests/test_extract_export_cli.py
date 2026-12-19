import csv
import io
import json
from pathlib import Path

from lead_parser import extract_from_email, find_duplicates, parse_adf, to_csv, to_json
from lead_parser.cli import main

SAMPLES = Path(__file__).parent.parent / "samples"


def test_extracts_one_lead_from_text_and_html_email():
    blocks = extract_from_email((SAMPLES / "lead_email.eml").read_text())
    # The lead is in both the text and HTML parts but is returned once.
    assert len(blocks) == 1
    [lead] = parse_adf(blocks[0])
    assert lead.customer.email == "jane.doe@example.com"


def test_duplicates_match_on_phone():
    leads = parse_adf((SAMPLES / "multi_lead.xml").read_text())
    assert find_duplicates(leads) == [(0, 1)]


def test_json_export():
    leads = parse_adf((SAMPLES / "single_lead.xml").read_text())
    [data] = json.loads(to_json(leads))
    assert data["customer"]["full_name"] == "Jane Doe"
    assert data["is_contactable"] is True
    assert data["trade_ins"][0]["make"] == "Honda"


def test_csv_export():
    leads = parse_adf((SAMPLES / "single_lead.xml").read_text())
    [row] = list(csv.DictReader(io.StringIO(to_csv(leads))))
    assert row["make"] == "Mazda"
    assert row["phone"] == "+14085550142"
    assert row["has_trade_in"] == "yes"


def test_cli_csv_output_flags_duplicate(tmp_path, capsys):
    out = tmp_path / "leads.csv"
    code = main([str(SAMPLES / "multi_lead.xml"), "--format", "csv", "-o", str(out)])
    assert code == 0
    rows = list(csv.DictReader(out.open()))
    assert len(rows) == 2
    assert "Possible duplicate of lead #1" in rows[1]["warnings"]
    assert "Parsed 2 lead(s)" in capsys.readouterr().err


def test_cli_reports_bad_files(tmp_path, capsys):
    bad = tmp_path / "bad.xml"
    bad.write_text("<not-adf/>")
    code = main([str(bad), str(SAMPLES / "single_lead.xml")])
    assert code == 1
    captured = capsys.readouterr()
    assert "expected <adf>" in captured.err
    assert len(json.loads(captured.out)) == 1
