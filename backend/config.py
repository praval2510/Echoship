"""Server-side settings. Credentials are never accepted from mapping requests."""

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass
class Settings:
    mongo_uri: str = field(default="mongodb://127.0.0.1:27017", repr=False)
    database: str = "megatron"
    admin_key: str = field(default="", repr=False)
    workspace_keys: dict[str, str] = field(default_factory=dict, repr=False)
    provider: str = "disabled"
    model: str = ""
    api_key: str = field(default="", repr=False)
    base_url: str = ""
    max_calls: int = 10
    deadline: float = 30
    embedding: str = ""
    revision: str = ""

    @classmethod
    def from_env(cls):
        get = os.getenv
        provider = get("LLM_PROVIDER", "disabled").strip().lower()
        legacy = provider == "openrouter"
        settings = cls(
            mongo_uri=get("MONGO_URI") or cls.mongo_uri,
            database=get("MONGO_DB_NAME") or cls.database,
            admin_key=get("MEGATRON_ADMIN_KEY", "").strip(),
            workspace_keys=json.loads(get("MEGATRON_WORKSPACE_KEYS") or "{}"),
            provider=provider,
            model=get("LLM_MODEL") or (get("OPENROUTER_MODEL", "") if legacy else ""),
            api_key=get("LLM_API_KEY") or (get("OPENROUTER_API_KEY", "") if legacy else ""),
            base_url=get("LLM_BASE_URL", "").rstrip("/"),
            max_calls=int(get("LLM_MAX_CALLS") or "10"),
            deadline=float(get("LLM_DEADLINE_SECONDS") or "30"),
            embedding=get("EMBEDDING_MODEL", ""),
            revision=get("EMBEDDING_REVISION", ""),
        )
        if not (0 <= settings.max_calls <= 100 and 0 < settings.deadline <= 120):
            raise ValueError("Invalid LLM limits")
        keys = settings.workspace_keys
        if not isinstance(keys, dict) or (keys and not settings.admin_key):
            raise ValueError("Workspace keys require an admin key and a JSON key-to-workspace map")
        if any(len(k) < 24 or not k.isascii() for k in [*keys, settings.admin_key] if k) or "" in keys:
            raise ValueError("Use ASCII access keys of at least 24 characters")
        if settings.admin_key in keys or any(not isinstance(v, str) or not v for v in keys.values()):
            raise ValueError("Invalid workspace key configuration")
        return settings
