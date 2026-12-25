"""Keep original headers and positions. Never include cell values in a profile."""

import re
from datetime import date

from fastapi import HTTPException

from backend.services.ingestion import table


def infer_dtype(values):
    if not values:
        return "unknown"
    if {v.lower() for v in values} <= {"0", "1", "true", "false", "yes", "no"}:
        return "boolean-like"
    if any(re.fullmatch(r"0\d+", v) for v in values):
        return "string"
    if all(re.fullmatch(r"-?\d+(?:\.\d+)?", v) for v in values):
        return "number"
    try:
        for v in values:
            date.fromisoformat(v)
        return "date"
    except ValueError:
        return "string"


def profile(data, ext):
    headers, rows = table(data, ext, preview=True)
    if not rows:
        raise HTTPException(422, "Source files need at least one data row")
    profiles = []
    for i, name in enumerate(headers):
        if any(ord(ch) < 32 for ch in name):
            raise HTTPException(422, "Control characters in headers are unsupported")
        values = [r[i].strip() for r in rows if r[i].strip()]
        profiles.append(
            {
                "ordinal": i,
                "name": name,
                "dtype": infer_dtype(values),
                "sample_count": len(rows),
                "null_ratio": 1 - len(values) / len(rows),
                "uniqueness_ratio": len(set(values)) / len(values) if values else 0,
                "max_length": max(map(len, values), default=0),
            }
        )
    return profiles
