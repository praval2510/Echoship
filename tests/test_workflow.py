import csv
import io
import json

import mongomock
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from backend.config import Settings
from backend.main import create_app
from backend.services.providers import Completion

ADMIN = "admin-" + "a" * 32
KEY = "workspace-" + "b" * 32
SCHEMA = [{"field_name": "part_id", "aliases": ["SKU"], "required": True}, {"field_name": "price"}]


@pytest.fixture
def client():
    db = mongomock.MongoClient().test
    cfg = Settings(admin_key=ADMIN, workspace_keys={KEY: "isolated"})
    with TestClient(create_app(cfg, db=db), headers={"Authorization": "Bearer " + ADMIN}) as c:
        yield c


def schema(c, name="Warehouse", fields=SCHEMA, ws=None):
    ws = ws or c.post("/api/workspaces", json={"name": name}).json()["_id"]
    r = c.post(
        f"/api/workspaces/{ws}/schemas",
        data={"name": name},
        files={"file": ("schema.json", json.dumps({"fields": fields}))},
    )
    assert r.status_code == 201, r.text
    return ws, "/api/schemas/" + r.json()["_id"]


def upload(c, path, text, **data):
    r = c.post(path, data=data, files={"file": ("items.csv", text)})
    assert r.is_success, r.text
    return r.json()


def test_authentication_and_scope(client):
    w, root = schema(client)
    client.headers.clear()
    assert client.get(root).status_code == 401
    client.headers["Authorization"] = "Bearer " + KEY
    assert client.get("/api/bootstrap").json()["workspaces"] == []
    assert client.get(root).status_code == 404
    assert client.get(root + "/memory").status_code == 404
    assert client.get(f"/api/workspaces/{w}/schemas").status_code == 404
    assert client.post("/api/workspaces", json={"name": "Other"}).status_code == 403
    assert client.get(root, headers={"origin": "https://example.org"}).status_code == 403


def test_reviews_are_explicit_scoped_and_repeatable(client):
    _, root = schema(client)
    _, other = schema(client, "Other")
    run = upload(client, root + "/runs", "SKU,Label\n001,Apple\n")
    path = root + "/runs/" + run["_id"]
    assert client.get(other + "/runs/" + run["_id"]).status_code == 404
    assert client.get(path + "/export").status_code == 409
    body = {"revision": 0, "title": "Daily file", "actions": []}
    assert client.put(path + "?final=true", json=body).status_code == 409
    body["actions"] = [
        {"ordinal": 0, "action": "approve"},
        {"ordinal": 1, "action": "correct", "target": "bogus"},
    ]
    assert client.put(path, json=body).status_code == 422
    body["actions"][1]["target"] = "price"
    assert client.put(path, json=body).json()["revision"] == 1
    assert client.put(path, json=body).status_code == 409
    assert client.get(path).json()["actions"][1]["target"] == "price"
    body.update(revision=1, learn=True)
    result = client.put(path + "?final=true", json=body).json()
    assert result["state"] == "finalized"
    assert client.put(path + "?final=true", json=body).json() == result
    assert client.get(root + "/memory").json()["rules"] == []
    for _ in range(2):
        assert client.post(path + "/learn", content=b"").json()["revision"] == 1
    assert len(client.get(root + "/memory").json()["history"]) == 1
    assert client.delete(path + "?revision=2").status_code == 409
    assert "corrected" in client.get(path + "/export").text


def test_obligations_and_duplicates(client):
    _, root = schema(client)
    run = upload(client, root + "/runs", "SKU,SKU,Flag,City\n001,002,0,\n003,004,1,NY")
    assert len(run["rows"]) == 4
    assert run["rows"][0]["route"] == "duplicate_header"
    assert run["rows"][0]["dtype"] == "string"
    assert run["rows"][2]["dtype"] == "boolean-like"
    assert run["rows"][3]["null_ratio"] == 0.5
    path = root + "/runs/" + run["_id"] + "?final=true"
    body = {"revision": 0, "title": "Review", "actions": [{"ordinal": i, "action": "omit"} for i in range(4)]}
    assert client.put(path, json=body).status_code == 409
    body["actions"][0]["action"] = "approve"
    assert client.put(path, json=body).status_code == 422
    body["actions"][0]["action"] = "omit"
    body["exceptions"] = {"part_id": "Not applicable to this report"}
    assert client.put(path, json=body).json()["output"][0]["status"] == "unmapped"


def test_versioned_training_and_conflict_quarantine(client):
    w, root = schema(client)
    examples = (
        "source_field_name,target_field_name\nref,part_id\nref,part_id\nbad,unknown\n"
        "cost,price\ncost,part_id\n"
    )
    preview = upload(client, root + "/training", examples)
    assert preview["invalid_rows"] == [4] and preview["duplicates"] == 1
    assert preview["conflicts"] == ["cost"] and len(preview["changes"]) == 1
    assert client.get(root + "/memory").json()["revision"] == 0
    path = root + "/training/" + preview["_id"] + "/commit"
    for _ in range(2):
        assert client.post(path, json={"revision": 0}).json()["revision"] == 1
    assert upload(client, root + "/runs", "ref\nAC1")["rows"][0]["route"] == "memory"
    assert client.get(root + "/memory?template=new").json()["rules"] == []
    _, v2 = schema(client, fields=SCHEMA + ["manufacturer"], ws=w)
    assert client.get(v2).json()["version"] == 2
    assert client.get(v2 + "/memory").json()["rules"] == []
    assert (
        client.post(v2 + "/training/" + preview["_id"] + "/commit", json={"revision": 0}).status_code == 404
    )
    assert client.put(root + "/memory", json={"source": "ref", "target": None, "revision": 1}).is_success
    assert client.get(root + "/memory").json()["rules"] == []


def test_schema_formats_and_duplicate_names(client):
    w, root = schema(client)
    path = "/api/workspaces/" + w + "/schemas"
    assert (
        client.post(
            path, data={"name": "Invalid"}, files={"file": ("bad.csv", "field_name\nPlan ID\nplan_id")}
        ).status_code
        == 422
    )
    assert client.post(path, data={"name": "Healthcare", "example": "true"}).json()["field_count"] == 1995
    book = Workbook()
    book.active.append(["field_name", "aliases", "required"])
    book.active.append(["employee_id", "Emp ID|Payroll number", "Y"])
    stream = io.BytesIO()
    book.save(stream)
    resp = client.post(path, data={"name": "HR"}, files={"file": ("hr.xlsx", stream.getvalue())})
    assert resp.json()["required_count"] == 1
    assert client.post(root + "/runs", files={"file": ("items.csv", "header\n")}).status_code == 422


def test_safe_export(client):
    _, root = schema(client)
    run = upload(client, root + "/runs", '"Cost, USD",=input\n1,2\n')
    path = root + "/runs/" + run["_id"]
    body = {
        "revision": 0,
        "title": "Test",
        "actions": [
            {"ordinal": 0, "action": "correct", "target": "part_id"},
            {"ordinal": 1, "action": "omit"},
        ],
    }
    assert client.put(path + "?final=true", json=body).is_success
    rows = list(csv.DictReader(io.StringIO(client.get(path + "/export").text)))
    assert [r["source_column"] for r in rows] == ["Cost, USD", "'=input"]


def test_plugin_does_not_approve_or_receive_raw_values():
    class Plugin:
        name = "custom"
        calls = 0

        def complete(self, system, data, timeout):
            self.calls += 1
            assert "canary" not in data
            return Completion('{"action":"select","candidate_id":"C50","reason":"name_match"}', "fixture")

    plugin = Plugin()
    with TestClient(
        create_app(Settings(admin_key=ADMIN), mongomock.MongoClient().db, plugin),
        headers={"Authorization": "Bearer " + ADMIN},
    ) as c:
        w = c.post("/api/workspaces", json={"name": "Allowed", "allow_llm": True}).json()["_id"]
        _, root = schema(c, ws=w)
        upload(c, root + "/runs", "pric\ncanary")
        assert plugin.calls == 0
        r = upload(c, root + "/runs", "pric\ncanary", use_llm="true")
        assert plugin.calls == 1 and r["rows"][0]["proposal"] is None
        assert r["rows"][0]["route"] == "invalid_response"
        _, denied = schema(c, "Denied")
        assert (
            c.post(
                denied + "/runs", data={"use_llm": "true"}, files={"file": ("f.csv", "pric\n1")}
            ).status_code
            == 403
        )
