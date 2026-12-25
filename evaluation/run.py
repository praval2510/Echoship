"""Small deterministic smoke benchmark. Does not access MongoDB or a provider."""

import json
from pathlib import Path

from backend.config import Settings
from backend.services.decision import decide
from backend.services.target_schema import normalize, parse_schema


def evaluate():
    results = []
    for case in json.loads(Path(__file__).with_name("fixtures.json").read_text(encoding="utf8")):
        schema = {"fields": parse_schema(json.dumps(case["fields"]).encode(), ".json")}
        profiles = [
            {"name": name, "ordinal": i, "dtype": "unknown"} for i, name in enumerate(case["expected"])
        ]
        for mode in ["cold", "trained"]:
            rules = (
                {} if mode == "cold" else {normalize(k): {"target": v} for k, v in case["training"].items()}
            )
            rows, stats = decide(profiles, schema, rules, Settings())
            assert not stats["attempts"]
            for row in rows:
                gold = case["expected"][row["name"]]
                results.append(
                    {
                        "domain": case["domain"],
                        "mode": mode,
                        "source": row["name"],
                        "seen": row["name"] in case["training"],
                        "target": gold,
                        "proposal": row["proposal"],
                        "route": row["route"],
                        "retrieved": gold in {c["target"] for c in row["candidates"]},
                    }
                )
    return results


def summarize(rows):
    answerable = [r for r in rows if r["target"]]
    negative = [r for r in rows if not r["target"]]
    return {
        "answerable": len(answerable),
        "correct_proposals": sum(r["proposal"] == r["target"] for r in answerable),
        "retrieved_at_5": sum(r["retrieved"] for r in answerable),
        "expected_abstentions": len(negative),
        "abstained_on_negative": sum(r["proposal"] is None for r in negative),
    }


if __name__ == "__main__":
    results = evaluate()
    for mode in ["cold", "trained"]:
        rows = [r for r in results if r["mode"] == mode]
        print(mode, "all", summarize(rows))
        print(mode, "excluding training aliases", summarize([r for r in rows if not r["seen"]]))
    print("Synthetic smoke checks only. Repeated aliases measure reuse, not generalization.")
