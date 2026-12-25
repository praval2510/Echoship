"""Training means approving scoped examples. Predictions never write to this store."""

from collections import defaultdict

from fastapi import HTTPException

from backend.services.target_schema import normalize


def stage(rows, fields, active):
    canonical = {normalize(f["field_name"]): f["field_name"] for f in fields}
    groups = defaultdict(dict)
    invalid = []
    for index, row in enumerate(rows, 2):
        source = row.get("source_field_name", row.get("source_column", "")).strip()
        name = row.get("target_field_name", row.get("target_field", "")).strip()
        target = canonical.get(normalize(name))
        if not target or not normalize(source) or len(source) > 200 or any(ord(c) < 32 for c in source):
            invalid.append(index)
            continue
        groups[normalize(source)][target] = source
    if not rows:
        raise HTTPException(422, "No training examples")
    changes, conflicts = [], []
    unchanged = 0
    for key, choices in groups.items():
        if len(choices) > 1:
            conflicts.append(key)
            continue
        target, source = next(iter(choices.items()))
        previous = active.get(key, {}).get("target")
        if previous == target:
            unchanged += 1
        else:
            changes.append({"source": source, "target": target, "previous": previous})
    return {
        "total": len(rows),
        "changes": changes,
        "invalid_rows": invalid,
        "conflicts": conflicts,
        "duplicates": len(rows) - len(invalid) - sum(map(len, groups.values())),
        "unchanged": unchanged,
    }
