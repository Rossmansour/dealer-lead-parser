"""Command-line interface: lead-parser FILE [FILE ...] [--format json|csv]."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .adf import ADFParseError, parse_adf
from .export import find_duplicates, to_csv, to_json
from .extract import extract_from_email


def load_leads(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".eml":
        blocks = extract_from_email(text)
        if not blocks:
            raise ADFParseError("no ADF lead found in email")
    else:
        blocks = [text]
    leads = []
    for block in blocks:
        leads.extend(parse_adf(block))
    return leads


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="lead-parser",
        description="Turn ADF/XML dealership leads (.xml or .eml) into JSON or CSV.",
    )
    parser.add_argument("files", nargs="+", type=Path, help="ADF .xml files or lead emails (.eml)")
    parser.add_argument("-f", "--format", choices=["json", "csv"], default="json")
    parser.add_argument("-o", "--output", type=Path, help="write to a file instead of the screen")
    args = parser.parse_args(argv)

    leads, failed = [], 0
    for path in args.files:
        try:
            leads.extend(load_leads(path))
        except (OSError, ADFParseError) as exc:
            print(f"error: {path}: {exc}", file=sys.stderr)
            failed += 1

    for first, dup in find_duplicates(leads):
        leads[dup].warnings.append(f"Possible duplicate of lead #{first + 1}")

    output = to_csv(leads) if args.format == "csv" else to_json(leads) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)

    print(f"Parsed {len(leads)} lead(s), {failed} file(s) failed.", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
