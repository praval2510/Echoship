"""Only these adapters know how to speak a particular provider's wire format."""

import json
import math
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlsplit

import httpx

from backend.config import Settings


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    credits: float | None = None

    def __post_init__(self):
        if not isinstance(self.text, str) or len(self.text) > 4096:
            raise ValueError("Invalid model content")
        if not isinstance(self.model, str) or len(self.model) > 256:
            raise ValueError("Invalid model identifier")
        for count in (self.input_tokens, self.output_tokens):
            if count is not None and (type(count) is not int or not 0 <= count < 2**63):
                raise ValueError("Invalid token count")
        if self.credits is not None and (
            type(self.credits) not in (int, float)
            or not 0 <= self.credits < 2**63
            or not math.isfinite(self.credits)
        ):
            raise ValueError("Invalid usage cost")


class Provider(Protocol):
    name: str

    def complete(self, system: str, data: str, timeout: float) -> Completion: ...


class HTTPProvider:
    path = ""
    endpoint = ""

    def __init__(self, settings: Settings, client: httpx.Client):
        self.name = settings.provider
        self.model = settings.model
        self.key = settings.api_key
        self.client = client
        base = settings.base_url or self.endpoint
        parts = urlsplit(base)
        local = parts.hostname in {"127.0.0.1", "::1", "localhost"}
        if (
            not parts.hostname
            or parts.username
            or parts.password
            or parts.query
            or parts.fragment
            or not (parts.scheme == "https" or (local and parts.scheme == "http"))
        ):
            raise ValueError("Use a verified HTTPS provider base URL or a loopback server")
        if not self.model or (not self.key and not local):
            raise ValueError("Configure LLM_MODEL and a key for hosted providers")
        self.url = base.rstrip("/") + self.path

    def post(self, payload: dict, timeout: float, headers: dict | None = None):
        if headers is None:
            headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        with self.client.stream("POST", self.url, json=payload, headers=headers, timeout=timeout) as response:
            response.raise_for_status()
            data = bytearray()
            for chunk in response.iter_bytes():
                if len(data) + len(chunk) > 256 * 1024:
                    raise ValueError("Provider reply exceeds limit")
                data.extend(chunk)
        return json.loads(data)


class OpenAICompatible(HTTPProvider):
    endpoint = "https://api.openai.com/v1"
    path = "/chat/completions"

    def complete(self, system, data, timeout):
        body = self.post(
            {
                "model": self.model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": data}],
                "max_completion_tokens": 256,
                "response_format": {"type": "json_object"},
            },
            timeout,
        )
        choice = body["choices"][0]
        if choice.get("finish_reason") != "stop" or choice["message"].get("refusal"):
            raise ValueError("Incomplete response")
        usage = body.get("usage") or {}
        return Completion(
            choice["message"]["content"],
            body.get("model", self.model),
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            usage.get("cost"),
        )


class OpenRouter(OpenAICompatible):
    endpoint = "https://openrouter.ai/api/v1"


class Anthropic(HTTPProvider):
    endpoint = "https://api.anthropic.com/v1"
    path = "/messages"

    def complete(self, system, data, timeout):
        body = self.post(
            {
                "model": self.model,
                "system": system,
                "max_tokens": 256,
                "messages": [{"role": "user", "content": data}],
            },
            timeout,
            {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
        )
        if body["stop_reason"] != "end_turn" or len(body["content"]) != 1:
            raise ValueError("Incomplete response")
        usage = body.get("usage") or {}
        return Completion(
            body["content"][0]["text"],
            body.get("model", self.model),
            usage.get("input_tokens"),
            usage.get("output_tokens"),
        )


class Ollama(HTTPProvider):
    endpoint = "http://127.0.0.1:11434/api"
    path = "/chat"

    def complete(self, system, data, timeout):
        body = self.post(
            {
                "model": self.model,
                "stream": False,
                "format": "json",
                "options": {"num_predict": 256},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": data}],
            },
            timeout,
        )
        if not body.get("done") or body.get("done_reason", "stop") != "stop":
            raise ValueError("Incomplete response")
        return Completion(
            body["message"]["content"],
            body.get("model", self.model),
            body.get("prompt_eval_count"),
            body.get("eval_count"),
        )


ADAPTERS = {
    "openai": OpenAICompatible,
    "openai-compatible": OpenAICompatible,
    "openrouter": OpenRouter,
    "anthropic": Anthropic,
    "ollama": Ollama,
}


def make_provider(settings: Settings, client: httpx.Client) -> Provider | None:
    if settings.provider == "disabled":
        return None
    if settings.provider not in ADAPTERS:
        raise ValueError("Unknown LLM_PROVIDER")
    if settings.provider == "openai-compatible" and not settings.base_url:
        raise ValueError("Custom endpoints require LLM_BASE_URL")
    return ADAPTERS[settings.provider](settings, client)
