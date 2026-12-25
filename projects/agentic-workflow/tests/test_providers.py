"""Tests for the provider layer. They use the real SDKs over a fake network."""

import json
from datetime import UTC, date, datetime

import anthropic
import httpx2
import openai
import pytest

import providers
from agent import TOOLS, run_batch
from providers import (
    KEYS, ClaudeProvider, OpenAICompatibleProvider, Price, ProviderError, Tokens, deepseek_price,
    make_provider,
)

FAKE_KEY = "test-key-that-must-never-be-logged"
TODAY = date(2027, 1, 4)
POST = {"id": "x", "input": "Role: AI Automation Engineer\nLocation: Remote\nKey skills:\n- Python\n- MCP"}
GOOD = {"remote": "yes", "main_work": "building", "years_required": None, "still_open": True,
        "evidence": ["Location: Remote"], "reason": "Remote building work", "decision": "shortlist"}


def deepseek_body(name="record_decision", arguments=json.dumps(GOOD), finish="tool_calls", **message):
    return {"id": "1", "object": "chat.completion", "created": 0, "model": "deepseek-flash",
            "choices": [{"index": 0, "finish_reason": finish, "message": {
                "role": "assistant", "content": None, "tool_calls": [
                    {"id": "call_1", "type": "function",
                     "function": {"name": name, "arguments": arguments}}], **message}}],
            "usage": {"prompt_tokens": 1000, "completion_tokens": 100, "total_tokens": 1100,
                      "prompt_tokens_details": {"cached_tokens": 400}}}


def claude_body(args=GOOD, stop="tool_use"):
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
            "content": [{"type": "tool_use", "id": "toolu_1", "name": "record_decision", "input": args}],
            "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 500, "output_tokens": 100, "cache_read_input_tokens": 300,
                      "cache_creation_input_tokens": 200}}


def fake(kind, *answers):
    """Return a provider whose network plays back (status, body) pairs, and what was sent."""
    answers, seen = list(answers), []

    def handler(request):
        seen.append((request, json.loads(request.content)))
        answer = answers.pop(0) if len(answers) > 1 else answers[0]
        if isinstance(answer, Exception):
            raise answer
        return httpx2.Response(answer[0], json=answer[1])

    transport = httpx2.MockTransport(handler)
    if kind == "claude":
        client = anthropic.Anthropic(api_key=FAKE_KEY, base_url="https://api.anthropic.com",
                                     max_retries=0,
                                     http_client=anthropic.DefaultHttpxClient(transport=transport))
        return ClaudeProvider(client=client), seen
    client = openai.OpenAI(api_key=FAKE_KEY, base_url="https://api.deepseek.com", max_retries=0,
                           http_client=openai.DefaultHttpxClient(transport=transport))
    return OpenAICompatibleProvider(kind, client=client), seen


BODIES = {"deepseek": deepseek_body(), "claude": claude_body()}


@pytest.mark.parametrize("kind", BODIES)
def test_the_same_agent_runs_on_every_provider(kind):
    provider, seen = fake(kind, (200, BODIES[kind]))
    run = run_batch(provider, [POST], TODAY)[0]
    assert (run.by_model, run.provider, run.result.decision) == (True, kind, "shortlist")
    assert (run.input_tokens, run.output_tokens) == (1000, 100) and run.cost > 0
    assert len(seen[0][1]["tools"]) == len(TOOLS)


@pytest.mark.parametrize("kind", BODIES)
@pytest.mark.parametrize(
    ("status", "stops"), [(400, False), (401, True), (402, True), (403, True), (429, False), (503, False)])
def test_api_errors_fall_back_without_leaking_the_key(kind, status, stops):
    leaky = {"error": {"message": f"Incorrect API key provided: {FAKE_KEY}", "type": "x"}}
    provider, seen = fake(kind, (status, leaky))
    runs = run_batch(provider, [POST, {**POST, "id": "y"}], TODAY)
    assert not any(run.by_model for run in runs) and str(status) in runs[0].fallback
    assert len(seen) == (1 if stops else 2)
    assert FAKE_KEY not in json.dumps([run.trace() for run in runs]) + repr(runs)


@pytest.mark.parametrize("kind", BODIES)
@pytest.mark.parametrize("error", [httpx2.ConnectError("no"), httpx2.ReadTimeout("slow")])
def test_connection_problems_fall_back(kind, error):
    provider, _ = fake(kind, error)
    run = run_batch(provider, [POST], TODAY)[0]
    assert run.fallback == f"couldn't reach the {kind} API"


def test_deepseek_request_and_tool_results():
    provider, seen = fake("deepseek", (200, deepseek_body("days_until", '{"day": "soon"}')),
                          (200, deepseek_body()))
    run = run_batch(provider, [POST], TODAY)[0]
    request, first = seen[0]
    assert str(request.url) == "https://api.deepseek.com/chat/completions"
    assert (first["model"], first["temperature"]) == ("deepseek-chat", 0)
    assert first["thinking"] == {"type": "disabled"}
    assistant, tool = seen[1][1]["messages"][-2:]
    assert assistant["tool_calls"][0]["id"] == tool["tool_call_id"] == "call_1"
    assert tool["content"].startswith("Error: ")
    assert run.model == "deepseek-flash"  # The model that answered, not the name requested.


@pytest.mark.parametrize("arguments", ["{not json", "", "null", "[1]"])
def test_broken_json_from_deepseek_is_retried(arguments):
    provider, seen = fake("deepseek", (200, deepseek_body(arguments=arguments)), (200, deepseek_body()))
    run = run_batch(provider, [POST], TODAY)[0]
    assert run.by_model and run.retries == 1 and len(seen) == 2


@pytest.mark.parametrize("body", [{**deepseek_body(), "choices": []}, {**deepseek_body(), "usage": None}])
def test_unusable_deepseek_responses_fall_back(body):
    provider, _ = fake("deepseek", (200, body))
    assert "unusable response" in run_batch(provider, [POST], TODAY)[0].fallback


def test_claude_request():
    provider, seen = fake("claude", (200, claude_body()))
    run_batch(provider, [POST], TODAY)
    request, body = seen[0]
    assert "server-side-fallback-2026-07-01" in request.headers["anthropic-beta"]
    assert body["fallbacks"] == "default" and all(tool["strict"] for tool in body["tools"])
    assert "tool_choice" not in body and "temperature" not in body


def test_cost_uses_real_token_counts_and_cache_prices():
    price = Price(input=1, output=10, cached_input=0.1, cache_write=2)
    assert Tokens(1_000_000, 100_000).cost(price) == pytest.approx(2.0)
    assert Tokens(1_000_000, 0, cached=500_000, cache_write=100_000).cost(price) == pytest.approx(0.65)


@pytest.mark.parametrize(
    ("moment", "peak"),
    [("2026-12-25T05:30", False), ("2026-12-25T06:00", True), ("2026-12-25T09:59", True),
     ("2026-12-25T10:00", False), ("2026-12-25T01:00", True), ("2026-12-26T07:00", False)])
def test_deepseek_peak_hours(moment, peak):
    price = deepseek_price(datetime.fromisoformat(moment).replace(tzinfo=UTC))
    assert price == (Price(0.30, 1.20, 0.006) if peak else Price(0.15, 0.60, 0.003))


# Choosing a provider.

@pytest.fixture
def no_keys(monkeypatch):
    for name in KEYS.values():
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


def test_auto_takes_the_first_provider_with_a_key(no_keys):
    provider, reason = make_provider()
    assert provider is None and "DEEPSEEK_API_KEY or ANTHROPIC_API_KEY" in reason
    no_keys.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
    assert make_provider()[0].name == "claude"
    no_keys.setenv("DEEPSEEK_API_KEY", FAKE_KEY)
    assert make_provider()[0].name == "deepseek"


@pytest.mark.parametrize("value", [None, "", "  "])
def test_a_chosen_provider_without_a_key_uses_the_rules(no_keys, value):
    if value is not None:
        no_keys.setenv("DEEPSEEK_API_KEY", value)
    no_keys.setenv("ANTHROPIC_API_KEY", FAKE_KEY)  # Must not switch vendor without being asked.
    provider, reason = make_provider("deepseek")
    assert provider is None and reason == "no API key found (DEEPSEEK_API_KEY)"
    run = run_batch(provider, [POST], TODAY, unavailable=reason)[0]
    assert run.fallback == reason and run.result.decision == "shortlist"


@pytest.mark.parametrize("mode", ["deepseek", "claude"])
def test_a_model_without_a_price_is_refused(no_keys, mode):
    no_keys.setenv(KEYS[mode], FAKE_KEY)
    with pytest.raises(ValueError, match="No price is recorded"):
        make_provider(mode, "mystery-model")


def test_rules_and_mock_need_no_key(no_keys):
    assert make_provider("rules") == (None, None)
    assert make_provider("mock")[0].name == "mock"


def test_provider_error_text_is_ours():
    assert "Incorrect" not in str(providers._status_error("deepseek", 401))
    assert issubclass(ProviderError, Exception)
