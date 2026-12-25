"""Closed-set retrieval. Proposals, policy and human decisions are separate."""

import time
from collections import Counter

from opentelemetry import trace
from rapidfuzz import fuzz, process

from backend.services.heuristics import LexicalIndex
from backend.services.llm_service import Budget, choose
from backend.services.target_schema import normalize


def structurally_ambiguous(source, target):
    """Do not infer an identifier or a numbered slot from a shared prefix alone."""
    left, right = source.split(), normalize(target).split()
    if not left or not right:
        return True
    identifiers = {"id", "identifier", "key", "number", "no", "code"}
    if right[-1] in identifiers and not identifiers.intersection(left):
        return True
    return right[-1].isdigit() and left[-1] != right[-1]


def rank(lexical, semantic, historic):
    scores = {}
    for channel, values in (("lexical", lexical), ("semantic", semantic), ("memory", historic)):
        for pos, (name, value) in enumerate(values.items(), 1):
            item = scores.setdefault(name, {"target": name, "channels": {}, "rank_score": 0})
            item["channels"][channel] = {"rank": pos, "score": value}
            item["rank_score"] += 1 / (60 + pos)
    return sorted(scores.values(), key=lambda x: (-x["rank_score"], x["target"]))[:5]


def decide(profiles, schema, rules, settings, provider=None, dense=None):
    fields = schema["fields"]
    by_name = {f["field_name"]: f for f in fields}
    index = LexicalIndex(fields)
    counts = Counter(normalize(p["name"]) for p in profiles)
    rows, unresolved = [], []
    budget = Budget(settings.max_calls, time.monotonic() + settings.deadline)
    for p in profiles:
        key = normalize(p["name"])
        options = set(index.labels.get(key, set()))
        if key in rules and rules[key]["target"] in by_name:
            options.add(rules[key]["target"])
        row = {**p, "proposal": None, "route": "unmatched", "candidates": []}
        rows.append(row)
        if options:
            row["candidates"] = [
                {"target": n, "channels": {"exact": {"rank": 1}}} for n in sorted(options)[:5]
            ]
            if len(options) > 1:
                row["route"] = "conflict"
            else:
                row["proposal"] = next(iter(options))
                row["route"] = "memory" if key in rules else "schema_or_alias"
        elif key:
            unresolved.append(row)

    dense_results = [{} for _ in unresolved]
    dense_status = "off"
    if dense is not None:
        try:
            with trace.get_tracer(__name__).start_as_current_span("retrieval.dense"):
                dense_results = dense.search(schema, unresolved)
            dense_status = "ready"
        except (OSError, RuntimeError, ValueError, ImportError):
            dense_status = "unavailable"
    sources = list(rules)
    for row, semantic in zip(unresolved, dense_results, strict=True):
        key = normalize(row["name"])
        previous = {}
        for source, score, _ in process.extract(
            key, sources, scorer=fuzz.token_sort_ratio, limit=10, score_cutoff=75
        ):
            name = rules[source]["target"]
            if name in by_name:
                previous.setdefault(name, round(score / 100, 4))
        lexical = index.retrieve(key)
        candidates = rank(lexical, semantic, previous)
        row["candidates"] = candidates
        if candidates and structurally_ambiguous(key, candidates[0]["target"]):
            row["route"] = "needs_context"
        elif candidates and provider and counts[key] == 1:
            offered = [by_name[c["target"]] for c in candidates]
            row["proposal"], row["route"] = choose(provider, row, offered, budget)
        elif candidates:
            best = candidates[0]
            scores = [max(lexical.get(c["target"], 0), previous.get(c["target"], 0)) for c in candidates]
            if scores[0] >= 0.75 and scores[0] - max(scores[1:], default=0) >= 0.08:
                row.update(proposal=best["target"], route="local_suggestion")
            else:
                row["route"] = "insufficient_evidence"
    for row in rows:
        if counts[normalize(row["name"])] > 1:
            row.update(proposal=None, route="duplicate_header")
    return rows, {
        "attempts": budget.attempts,
        "dense": dense_status,
        "routes": dict(Counter(r["route"] for r in rows)),
    }
