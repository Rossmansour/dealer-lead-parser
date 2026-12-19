"""Find ADF documents inside lead emails.

Lead emails often wrap the XML in a plain-text or HTML body, or send it as an
attachment. This module pulls every <adf>...</adf> block out of a raw email.
"""

from __future__ import annotations

import email
import html
import re
from email import policy

_ADF_BLOCK = re.compile(r"<adf\b.*?</adf\s*>", re.IGNORECASE | re.DOTALL)


def find_adf_blocks(text: str) -> list[str]:
    """Return every <adf>...</adf> block in a piece of text."""
    blocks = _ADF_BLOCK.findall(text)
    if not blocks and "&lt;adf" in text.lower():
        # HTML emails sometimes escape the XML.
        blocks = _ADF_BLOCK.findall(html.unescape(text))
    return blocks


def extract_from_email(raw_email: str) -> list[str]:
    """Return the ADF blocks found in a raw email (.eml) message."""
    message = email.message_from_string(raw_email, policy=policy.default)
    blocks: list[str] = []
    for part in message.walk():
        if part.is_multipart():
            continue
        content_type = part.get_content_type()
        filename = (part.get_filename() or "").lower()
        if content_type in ("text/plain", "text/html", "text/xml", "application/xml") or filename.endswith(
            (".xml", ".adf")
        ):
            payload = part.get_payload(decode=True) or b""
            charset = part.get_content_charset() or "utf-8"
            blocks.extend(find_adf_blocks(payload.decode(charset, errors="replace")))
    # The same lead is often in both the text and HTML parts.
    return list(dict.fromkeys(blocks))
