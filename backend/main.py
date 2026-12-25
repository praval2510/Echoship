"""Megatron v2. The browser and API share one origin."""

import hashlib
import json
import logging
import secrets
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from threading import BoundedSemaphore
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from bson import BSON
from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from opentelemetry import trace
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from backend.config import BASE_DIR, Settings
from backend.models import CommitImport, ModelPermission, Name, ReviewEdit, RuleEdit, Workspace
from backend.services import decision, ingestion, memory, profiler, review, target_schema, training
from backend.services.providers import make_provider
from backend.services.vector_store import DenseSearch

log = logging.getLogger("uvicorn.error")
ROOT = "/api/schemas/{schema_id}"
LOCAL = {"localhost", "127.0.0.1", "::1"}


def identifier():
    return uuid4().hex


def require(doc):
    if not doc:
        raise HTTPException(404, "Resource not found")
    return doc


def check_size(doc):
    if len(BSON.encode(doc)) > 12 * 1024**2:
        raise HTTPException(413, "Record exceeds the storage budget")


def create_app(settings=None, db=None, provider=None, dense=None):
    cfg = settings or Settings.from_env()
    connection = None
    if db is None:
        connection = MongoClient(
            cfg.mongo_uri, connect=False, serverSelectionTimeoutMS=3000, socketTimeoutMS=10000
        )
        db = connection[cfg.database]
    client = httpx.Client(follow_redirects=False, timeout=12)
    selector = provider if provider is not None else make_provider(cfg, client)
    jobs = BoundedSemaphore(2)

    @asynccontextmanager
    async def lifespan(app):
        nonlocal dense
        try:
            db.workspaces.create_index("key", unique=True)
            db.schemas.create_index([("workspace", 1), ("key", 1), ("version", -1)], unique=True)
            db.reviews.create_index([("schema", 1), ("updated", -1)])
            db.previews.create_index("expires", expireAfterSeconds=0)
            if dense is None and cfg.embedding:
                try:
                    dense = DenseSearch(cfg.embedding, cfg.revision)
                except Exception:
                    log.warning("Local encoder unavailable. Using lexical retrieval.")
            yield
        finally:
            client.close()
            if connection is not None:
                connection.close()

    app = FastAPI(title="Megatron", version="2.0", lifespan=lifespan)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.url.path.startswith("/api/"):
            host = request.url.hostname
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).netloc.lower() != request.headers.get("host", "").lower():
                return JSONResponse({"detail": "Cross-origin requests denied"}, 403)
            if not cfg.admin_key:
                if not request.client or request.client.host not in LOCAL or host not in LOCAL:
                    return JSONResponse({"detail": "Local access only. Configure an admin key."}, 403)
                request.state.workspace = None
            else:
                key = request.headers.get("authorization", "").removeprefix("Bearer ")
                if secrets.compare_digest(key.encode(), cfg.admin_key.encode()):
                    request.state.workspace = None
                elif key in cfg.workspace_keys:
                    request.state.workspace = cfg.workspace_keys[key]
                else:
                    return JSONResponse({"detail": "Access key required"}, 401)
            if request.method in {"POST", "PUT", "PATCH"}:
                length = request.headers.get("content-length", "")
                if not length.isdecimal() or len(length) > 10 or int(length) > ingestion.MAX_BYTES + 65536:
                    return JSONResponse({"detail": "Supply a bounded body up to 5 MiB"}, 413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        error = exc.errors()[0]
        return JSONResponse({"detail": f"Invalid {'.'.join(map(str, error['loc'][1:]))}"}, 422)

    @app.exception_handler(PyMongoError)
    async def database_error(request, exc):
        if isinstance(exc, DuplicateKeyError):
            return JSONResponse({"detail": "Already exists or concurrently updated"}, 409)
        return JSONResponse({"detail": "Database unavailable. Refresh before retrying."}, 503)

    def workspace(request, workspace_id):
        if request.state.workspace and request.state.workspace != workspace_id:
            raise HTTPException(404, "Resource not found")
        return require(db.workspaces.find_one({"_id": workspace_id}))

    def catalogue(request, schema_id):
        query = {"_id": schema_id}
        if request.state.workspace:
            query["workspace"] = request.state.workspace
        return require(db.schemas.find_one(query))

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/ready")
    def ready():
        db.command("ping")
        return {"database": "ready", "retrieval": "hybrid" if dense else "lexical"}

    @app.get("/api/bootstrap")
    def bootstrap(request: Request):
        scope = request.state.workspace
        return {
            "workspaces": list(db.workspaces.find({"_id": scope} if scope else {}).sort("name")),
            "admin": scope is None,
            "provider": selector.name if selector else "disabled",
            "model": cfg.model if selector else "",
            "semantic": dense is not None,
            "semantic_requested": bool(cfg.embedding),
        }

    @app.post("/api/workspaces", status_code=201)
    def new_workspace(request: Request, body: Workspace):
        if request.state.workspace:
            raise HTTPException(403, "Workspace creation requires admin access")
        key = target_schema.normalize(body.name)
        if not key:
            raise HTTPException(422, "Invalid workspace name")
        doc = {"_id": identifier(), "key": key, **body.model_dump()}
        db.workspaces.insert_one(doc)
        return doc

    @app.put("/api/workspaces/{workspace_id}/model-permission")
    def permission(request: Request, workspace_id: str, body: ModelPermission):
        if request.state.workspace:
            raise HTTPException(403, "Only the administrator can authorize provider access")
        workspace(request, workspace_id)
        db.workspaces.update_one({"_id": workspace_id}, {"$set": body.model_dump()})
        return body

    @app.get("/api/workspaces/{workspace_id}/schemas")
    def schemas(request: Request, workspace_id: str):
        workspace(request, workspace_id)
        return list(db.schemas.find({"workspace": workspace_id}, {"fields": 0}).sort("created", -1))

    @app.post("/api/workspaces/{workspace_id}/schemas", status_code=201)
    def register(
        request: Request,
        workspace_id: str,
        name: Name = Form(),
        file: UploadFile | None = None,
        example: bool = Form(False),
    ):
        workspace(request, workspace_id)
        if example == bool(file):
            raise HTTPException(422, "Choose a schema file or the bundled example")
        data, ext = (
            ((BASE_DIR / "target_schema.json").read_bytes(), ".json")
            if example
            else ingestion.read_upload(file)
        )
        fields = target_schema.parse_schema(data, ext, example=example)
        key = target_schema.normalize(name)
        if not key:
            raise HTTPException(422, "Invalid schema name")
        prev = db.schemas.find_one({"workspace": workspace_id, "key": key}, sort=[("version", -1)])
        digest = target_schema.fingerprint(fields)
        if prev and prev["digest"] == digest:
            raise HTTPException(409, "Fields are identical to the latest version")
        old_names = {f["field_name"] for f in prev["fields"]} if prev else set()
        names = {f["field_name"] for f in fields}
        doc = {
            "_id": identifier(),
            "workspace": workspace_id,
            "name": name,
            "key": key,
            "version": prev["version"] + 1 if prev else 1,
            "created": memory.now(),
            "digest": digest,
            "added": len(names - old_names),
            "removed": len(old_names - names),
            **target_schema.summary(fields),
        }
        db.schemas.insert_one({**doc, "fields": fields})
        return doc

    @app.get(ROOT)
    def get_schema(request: Request, schema_id: str):
        return catalogue(request, schema_id)

    @app.post(ROOT + "/profile")
    def inspect_source(request: Request, schema_id: str, file: UploadFile):
        catalogue(request, schema_id)
        return profiler.profile(*ingestion.read_upload(file))

    @app.get(ROOT + "/memory")
    def list_memory(request: Request, schema_id: str, template: Name = "default"):
        catalogue(request, schema_id)
        revision, active, events = memory.snapshot(db, schema_id, template)
        return {"revision": revision, "rules": list(active.values()), "history": events}

    @app.put(ROOT + "/memory")
    def edit_rule(request: Request, schema_id: str, body: RuleEdit):
        schema = catalogue(request, schema_id)
        if not target_schema.normalize(body.source) or (
            body.target is not None and body.target not in {f["field_name"] for f in schema["fields"]}
        ):
            raise HTTPException(422, "Unknown target or invalid source")
        rev = memory.commit(
            db,
            schema_id,
            body.template,
            body.revision,
            identifier(),
            [{"source": body.source, "target": body.target}],
            "manual",
        )
        return {"revision": rev}

    @app.post(ROOT + "/training")
    def preview_import(request: Request, schema_id: str, file: UploadFile, template: Name = Form("default")):
        schema = catalogue(request, schema_id)
        revision, active, _ = memory.snapshot(db, schema_id, template)
        diff = training.stage(ingestion.records(*ingestion.read_upload(file)), schema["fields"], active)
        doc = {
            "_id": identifier(),
            "schema": schema_id,
            "template": template,
            "revision": revision,
            "expires": datetime.now(UTC) + timedelta(hours=1),
            **diff,
        }
        check_size(doc)
        db.previews.insert_one(doc)
        return doc

    @app.post(ROOT + "/training/{preview_id}/commit")
    def import_training(request: Request, schema_id: str, preview_id: str, body: CommitImport):
        catalogue(request, schema_id)
        doc = require(
            db.previews.find_one(
                {"_id": preview_id, "schema": schema_id, "expires": {"$gt": datetime.now(UTC)}}
            )
        )
        if doc["revision"] != body.revision:
            raise HTTPException(409, "Preview revision mismatch")
        changes = [{"source": c["source"], "target": c["target"]} for c in doc["changes"]]
        rev = memory.commit(db, schema_id, doc["template"], body.revision, preview_id, changes, "training")
        return {"revision": rev, "approved": len(changes)}

    @app.post(ROOT + "/runs", status_code=201)
    def map_source(
        request: Request,
        schema_id: str,
        file: UploadFile,
        template: Name = Form("default"),
        title: Name = Form("Untitled"),
        use_llm: bool = Form(False),
    ):
        schema = catalogue(request, schema_id)
        owner = workspace(request, schema["workspace"])
        if use_llm and (not selector or not owner["allow_llm"]):
            raise HTTPException(403, "Provider unavailable or not enabled for this workspace")
        if not jobs.acquire(blocking=False):
            raise HTTPException(429, "Mapping capacity reached. Try again later.")
        started = time.monotonic()
        try:
            with trace.get_tracer(__name__).start_as_current_span("mapping.run"):
                profiles = profiler.profile(*ingestion.read_upload(file))
                revision, rules, _ = memory.snapshot(db, schema_id, template)
                rows, stats = decision.decide(
                    profiles, schema, rules, cfg, selector if use_llm else None, dense
                )
                stats.update(
                    duration_ms=round((time.monotonic() - started) * 1000),
                    provider=selector.name if use_llm else "disabled",
                )
                doc = {
                    "_id": identifier(),
                    "schema": schema_id,
                    "schema_digest": schema["digest"],
                    "template": template,
                    "template_key": target_schema.normalize(template),
                    "memory_revision": revision,
                    "title": title,
                    "revision": 0,
                    "updated": memory.now(),
                    "rows": rows,
                    "stats": stats,
                    "state": "draft",
                    "actions": [],
                    "exceptions": {},
                    "learn": False,
                }
                check_size(doc)
                db.reviews.insert_one(doc)
                log.info("mapping.completed %s", json.dumps({"run": doc["_id"], **stats}))
                return doc
        finally:
            jobs.release()

    @app.get(ROOT + "/runs")
    def list_runs(request: Request, schema_id: str, template: Name = "default", skip: int = 0):
        catalogue(request, schema_id)
        return list(
            db.reviews.find(
                {"schema": schema_id, "template_key": target_schema.normalize(template)},
                {"title": 1, "state": 1, "updated": 1, "revision": 1, "stats.routes": 1},
            )
            .sort("updated", -1)
            .skip(max(0, skip))
            .limit(50)
        )

    @app.get(ROOT + "/runs/{run_id}")
    def read_run(request: Request, schema_id: str, run_id: str):
        catalogue(request, schema_id)
        return require(db.reviews.find_one({"_id": run_id, "schema": schema_id}))

    @app.delete(ROOT + "/runs/{run_id}")
    def cancel(request: Request, schema_id: str, run_id: str, revision: int):
        catalogue(request, schema_id)
        if not db.reviews.delete_one(
            {"_id": run_id, "schema": schema_id, "revision": revision, "state": "draft"}
        ).deleted_count:
            raise HTTPException(409, "Only an unchanged draft can be deleted")
        return {"deleted": True}

    @app.put(ROOT + "/runs/{run_id}")
    def save_review(request: Request, schema_id: str, run_id: str, body: ReviewEdit, final: bool = False):
        schema = catalogue(request, schema_id)
        query = {"_id": run_id, "schema": schema_id}
        run = require(db.reviews.find_one(query))
        digest = hashlib.sha256(body.model_dump_json().encode()).hexdigest()
        if run["state"] == "finalized":
            if not final or digest != run.get("request_digest"):
                raise HTTPException(409, "Review is already finalized")
            return run
        if body.revision != run["revision"]:
            raise HTTPException(409, "Stale draft. Reload before editing.")
        output, changes = review.resolve(run, schema, body, final=final)
        updated = {**run, **body.model_dump(), "updated": memory.now(), "revision": body.revision + 1}
        if final:
            if body.learn and memory.snapshot(db, schema_id, run["template"])[0] != run["memory_revision"]:
                raise HTTPException(
                    409, "Memory changed. Finalize without learning or generate a fresh review."
                )
            updated.update(
                state="finalized",
                output=output,
                request_digest=digest,
                learning="pending" if changes else "off",
                changes=changes,
            )
        check_size(updated)
        if not db.reviews.replace_one(
            {**query, "revision": body.revision, "state": "draft"}, updated
        ).matched_count:
            raise HTTPException(409, "Concurrent edit. Refresh the review.")
        return updated

    @app.post(ROOT + "/runs/{run_id}/learn")
    def promote_review(request: Request, schema_id: str, run_id: str):
        run = read_run(request, schema_id, run_id)
        if run.get("learning") not in {"pending", "applied"}:
            raise HTTPException(409, "No authorized learning event")
        rev = memory.commit(
            db, schema_id, run["template"], run["memory_revision"], run_id, run["changes"], "review"
        )
        db.reviews.update_one({"_id": run_id}, {"$set": {"learning": "applied"}})
        return {"revision": rev}

    @app.get(ROOT + "/runs/{run_id}/export")
    def export(request: Request, schema_id: str, run_id: str):
        run = read_run(request, schema_id, run_id)
        if run["state"] != "finalized":
            raise HTTPException(409, "Finalize the review first")
        return Response(
            review.export_csv(run),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="mapping-{run_id[:8]}.csv"'},
        )

    app.mount("/", StaticFiles(directory=BASE_DIR / "frontend", html=True), name="frontend")
    return app


app = create_app()
