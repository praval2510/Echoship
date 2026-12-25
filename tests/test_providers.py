import json
import time

import httpx
import pytest

from backend.config import Settings
from backend.models import TargetField
from backend.services.llm_service import Budget, choose
from backend.services.providers import Completion, make_provider

SELECT = '{"action":"select","candidate_id":"C1","reason":"name_match"}'
PROFILE = {"name": "Cost", "dtype": "number", "values": ["private-canary"]}
FIELDS = [TargetField(field_name="unit_cost").model_dump()]


@pytest.mark.parametrize("name", ["openai", "openrouter", "openai-compatible", "anthropic", "ollama"])
def test_wire_contract(name):
    def handler(request):
        body = json.loads(request.content)
        assert body["model"] == "mock-model"
        assert "private-canary" not in request.content.decode()
        assert json.loads(body["messages"][-1]["content"])["targets"][0]["id"] == "C1"
        if name == "anthropic":
            assert request.url.path == "/v1/messages"
            assert request.headers["x-api-key"] == "sample"
            return httpx.Response(
                200,
                json={"stop_reason": "end_turn", "content": [{"text": SELECT}], "usage": {"input_tokens": 7}},
            )
        if name == "ollama":
            assert request.url.path == "/api/chat" and not body["stream"]
            return httpx.Response(
                200, json={"done": True, "message": {"content": SELECT}, "prompt_eval_count": 7}
            )
        assert request.headers["Authorization"] == "Bearer sample"
        assert request.url.path.endswith("/v1/chat/completions")
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": SELECT}}],
                "usage": {"prompt_tokens": 7},
            },
        )

    cfg = Settings(
        provider=name,
        model="mock-model",
        api_key="sample",
        base_url="https://example.invalid/v1" if name == "openai-compatible" else "",
    )
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        provider = make_provider(cfg, client)
        budget = Budget(1, time.monotonic() + 3)
        assert choose(provider, PROFILE, FIELDS, budget) == ("unit_cost", "model_name_match")
        assert budget.attempts[0]["input_tokens"] == 7
        assert choose(provider, PROFILE, FIELDS, budget) == (None, "budget_exhausted")


class Fake:
    name = "fixture"

    def __init__(self, response):
        self.response = response

    def complete(self, system, data, timeout):
        if isinstance(self.response, Exception):
            raise self.response
        return Completion(self.response, "fixture")


@pytest.mark.parametrize(
    "output",
    [
        SELECT.replace("C1", "C9"),
        SELECT.replace("C1", "unit_cost"),
        SELECT.replace("name_match", "alias_match"),
        SELECT.replace("name_match", "description_match"),
        SELECT.replace('"C1"', "null"),
        SELECT.replace("{", '{"confidence":0.99,'),
        SELECT.replace("{", '{"action":"select",'),
        '{"target":"not_in_schema","confidence":0.99}',
        "{}",
        "not JSON",
        None,
        "[]",
    ],
)
def test_invalid_answer_never_becomes_top_candidate(output):
    assert choose(Fake(output), PROFILE, FIELDS, Budget(1, time.monotonic() + 2)) == (
        None,
        "invalid_response",
    )


def test_abstention_and_timeout():
    abstain = '{"action":"abstain","candidate_id":null,"reason":"ambiguous"}'
    budget = Budget(4, time.monotonic() + 3)
    assert choose(Fake(abstain), PROFILE, FIELDS, budget) == (None, "abstained")
    assert choose(Fake(httpx.ReadTimeout("offline")), PROFILE, FIELDS, budget) == (None, "provider_timeout")
    assert choose(Fake(SELECT), PROFILE, FIELDS, budget) == (None, "provider_unavailable")
    assert len(budget.attempts) == 2


def test_disabled_and_insecure_provider():
    with httpx.Client() as client:
        assert make_provider(Settings(), client) is None
        with pytest.raises(ValueError):
            make_provider(
                Settings(provider="openai", base_url="http://example.org", model="x", api_key="test"), client
            )
