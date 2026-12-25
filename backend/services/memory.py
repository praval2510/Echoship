"""One atomic, revisioned event log per schema version and source template."""

from datetime import UTC, datetime

from bson import BSON
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from backend.services.target_schema import normalize


def now():
    return datetime.now(UTC).isoformat()


def scope(schema_id, template):
    key = normalize(template)
    if not key or len(key) > 200:
        raise HTTPException(422, "Invalid template")
    return f"{schema_id}:{key}"


def snapshot(db, schema_id, template):
    doc = db.rule_logs.find_one({"_id": scope(schema_id, template)}) or {"revision": 0, "events": []}
    rules = {}
    for event in doc["events"]:
        for pair in event["changes"]:
            key = normalize(pair["source"])
            if pair["target"] is None:
                rules.pop(key, None)
            else:
                rules[key] = pair
    return doc["revision"], rules, doc["events"]


def commit(db, schema_id, template, revision, operation, changes, origin):
    key = scope(schema_id, template)
    current, active, events = snapshot(db, schema_id, template)
    if any(e["operation"] == operation for e in events):
        return current
    if current != revision:
        raise HTTPException(409, "Memory changed. Refresh and review the changes again.")
    delta = [c for c in changes if active.get(normalize(c["source"]), {}).get("target") != c["target"]]
    if not delta:
        return current
    event = {"operation": operation, "changes": delta, "origin": origin, "at": now()}
    doc = {"_id": key, "revision": current + 1, "events": events + [event]}
    if len(BSON.encode(doc)) > 12 * 1024**2:
        raise HTTPException(413, "Template history is full. Archive before continuing.")
    try:
        if not current:
            db.rule_logs.insert_one(doc)
        elif not db.rule_logs.replace_one({"_id": key, "revision": current}, doc).matched_count:
            raise HTTPException(409, "Concurrent memory edit")
    except DuplicateKeyError as exc:
        raise HTTPException(409, "Concurrent memory creation") from exc
    return current + 1
