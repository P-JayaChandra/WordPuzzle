"""Safe CSV report generation utilities with spreadsheet-formula sanitization."""

from __future__ import annotations

import csv
import io
from typing import Iterable, Sequence


def _sanitize_cell(value: object) -> str:
    """Prevent CSV formula injection when opened in Excel/LibreOffice."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def build_csv_string(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """Render headers and rows into a UTF-8 CSV string."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([_sanitize_cell(h) for h in headers])
    for row in rows:
        writer.writerow([_sanitize_cell(cell) for cell in row])
    return buf.getvalue()
