"""Parse ADF/XML dealership sales leads into clean, structured data."""

from .adf import ADFParseError, parse_adf
from .export import find_duplicates, to_csv, to_json
from .extract import extract_from_email, find_adf_blocks
from .models import Customer, Lead, Vehicle

__all__ = [
    "ADFParseError",
    "Customer",
    "Lead",
    "Vehicle",
    "extract_from_email",
    "find_adf_blocks",
    "find_duplicates",
    "parse_adf",
    "to_csv",
    "to_json",
]

__version__ = "1.0.0"
