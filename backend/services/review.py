import csv
import io
from collections import Counter

from fastapi import HTTPException

from backend.services.target_schema import normalize


def resolve(run, schema, edit, *, final):
    targets = {f["field_name"] for f in schema["fields"]}
    obligations = {f["field_name"] for f in schema["fields"] if f["required"] or f["condition"]}
    actions = {a.ordinal: a for a in edit.actions}
    if len(actions) != len(edit.actions) or not actions.keys() <= set(range(len(run["rows"]))):
        raise HTTPException(422, "Invalid or duplicate source position")
    if not edit.exceptions.keys() <= obligations:
        raise HTTPException(422, "Unknown requirement exception")
    if final and len(actions) != len(run["rows"]):
        raise HTTPException(409, "Resolve every column before finalizing")
    counts = Counter(normalize(r["name"]) for r in run["rows"])
    output, changes = [], []
    for row in run["rows"]:
        action = actions.get(row["ordinal"])
        if not action:
            continue
        if action.action == "correct":
            target = action.target
        else:
            if action.target is not None:
                raise HTTPException(422, "Only corrections accept a target")
            target = row["proposal"] if action.action == "approve" else None
        if action.action != "omit" and target not in targets:
            raise HTTPException(422, "Select a valid target or explicitly omit this column")
        output.append(
            {
                "ordinal": row["ordinal"],
                "source": row["name"],
                "target": target,
                "status": {"omit": "unmapped", "approve": "approved", "correct": "corrected"}[action.action],
            }
        )
        key = normalize(row["name"])
        if edit.learn and target and key and counts[key] == 1:
            changes.append({"source": row["name"], "target": target})
    missing = obligations - {x["target"] for x in output}
    if final and missing - edit.exceptions.keys():
        raise HTTPException(409, "Resolve missing required fields or document each exception")
    if final and edit.exceptions.keys() - missing:
        raise HTTPException(422, "Remove exceptions for mapped fields")
    return output, changes


def export_csv(run):
    def safe(text):
        if text.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")) or text.startswith(
            ("\t", "\r", "\n")
        ):
            return "'" + text
        return text

    buf = io.StringIO(newline="")
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL)
    writer.writerow(["source_column", "target_field", "status", "source_position", "exception"])
    for row in run["output"]:
        writer.writerow(
            [safe(row["source"]), safe(row["target"] or ""), row["status"], row["ordinal"] + 1, ""]
        )
    for name, reason in run["exceptions"].items():
        writer.writerow(["", safe(name), "exception", "", safe(reason)])
    return buf.getvalue()
