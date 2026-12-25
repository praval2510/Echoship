import hashlib
import json
import re
import unicodedata
from collections import Counter

from bson import BSON
from fastapi import HTTPException
from pydantic import ValidationError

from backend.models import TargetField
from backend.services.ingestion import MAX_ROWS, records


def normalize(name: str):
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", unicodedata.normalize("NFKC", name))
    return " ".join(re.sub(r"[_\W]+", " ", text.casefold()).split())


def parse_schema(data: bytes, ext: str, *, example=False):
    if ext == ".json":
        try:
            raw = json.loads(data.decode("utf-8-sig"))
        except (UnicodeError, ValueError, RecursionError) as exc:
            raise HTTPException(422, "Invalid JSON schema") from exc
        if isinstance(raw, dict):
            raw = raw.get("fields")
    else:
        raw = records(data, ext)
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_ROWS:
        raise HTTPException(422, "Provide 1–5,000 target fields")
    fields, seen, ids = [], set(), set()
    for number, item in enumerate(raw, 1):
        if isinstance(item, str):
            item = {"field_name": item}
        if example:
            if item.get("description") is False:
                item["description"] = ""
            if item.get("required") == "Y (Pract & Role)":
                item.update(required=False, condition="Practitioner and Role — confirm applicability")
        try:
            row = TargetField.model_validate(item).model_dump()
        except ValidationError as exc:
            error = exc.errors(include_input=False)[0]
            raise HTTPException(
                422, f"Field {number}: {'.'.join(map(str, error['loc']))} {error['msg']}"
            ) from exc
        key = normalize(row["field_name"])
        if not key or key in seen:
            raise HTTPException(422, f"Field {number} has an empty or duplicate normalized name")
        row["field_id"] = row["field_id"] or row["field_name"]
        if row["field_id"] in ids:
            raise HTTPException(422, f"Field {number} has a duplicate field_id")
        ids.add(row["field_id"])
        seen.add(key)
        fields.append(row)
    if len(BSON.encode({"fields": fields})) > 10 * 1024**2:
        raise HTTPException(413, "Schema metadata exceeds storage limits")
    return fields


def fingerprint(fields):
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


def summary(fields):
    return {
        "field_count": len(fields),
        "required_count": sum(bool(f["required"] or f["condition"]) for f in fields),
        "categories": dict(Counter(f["category"] or "Other" for f in fields)),
    }
