from evaluation.run import evaluate


def test_replay_never_crosses_schema_or_loses_exact_bindings():
    results = evaluate()
    assert len(results) == 40
    trained = [row for row in results if row["mode"] == "trained" and row["seen"]]
    assert len(trained) == 4
    assert all(r["proposal"] == r["target"] and r["route"] == "memory" for r in trained)
    assert all(r["proposal"] == r["target"] for r in results if r["route"] == "schema_or_alias")
    assert all(r["proposal"] is None for r in results if r["target"] is None)
