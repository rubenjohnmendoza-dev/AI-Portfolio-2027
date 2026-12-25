"""One small interface over several LLM APIs, so the agent isn't tied to a vendor.

A provider takes a neutral conversation and returns a neutral Reply. Everything that differs
between vendors stays in this file: message format, tool format, errors, prices and keys.

To add an OpenAI-compatible service, add an entry to OPENAI_COMPATIBLE. Keys are read from the
environment by name. They are never printed, logged or put in an error message.
"""

import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal, Protocol

import anthropic
import openai


@dataclass(frozen=True)
class Price:
    """US dollars per million tokens."""

    input: float
    output: float
    cached_input: float
    cache_write: float = 0.0


@dataclass(frozen=True)
class Tokens:
    """input counts every prompt token. cached and cache_write are the parts billed differently."""

    input: int = 0
    output: int = 0
    cached: int = 0
    cache_write: int = 0

    def cost(self, price: Price) -> float:
        fresh = self.input - self.cached - self.cache_write
        return (fresh * price.input + self.cached * price.cached_input
                + self.cache_write * price.cache_write + self.output * price.output) / 1_000_000


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    args: Any  # None if the model's arguments weren't valid JSON.


@dataclass(frozen=True)
class ToolResult:
    call: ToolCall
    content: str
    is_error: bool = False


@dataclass
class Reply:
    stop: str  # "tools", "end", or the vendor's own word for an early stop.
    model: str  # The model the API says it used, which can differ from the one requested.
    tokens: Tokens
    cost: float
    calls: list[ToolCall] = field(default_factory=list)
    native: Any = None  # The vendor's own message, sent back unchanged on the next turn.


# A conversation is a list of: text from us, replies from the model, and tool results from us.
Turn = str | Reply | list[ToolResult]


class ProviderError(Exception):
    """The API couldn't answer. The message is ours and never includes the vendor's text,
    which could repeat part of a key. stop_batch means later posts would fail too."""

    def __init__(self, reason: str, stop_batch: bool = False):
        super().__init__(reason)
        self.stop_batch = stop_batch


class Provider(Protocol):
    name: str
    model: str
    max_output: int

    def price(self) -> Price: ...

    def chat(self, system: str, turns: list[Turn], tools: list[dict]) -> Reply: ...


def deepseek_price(now: datetime | None = None) -> Price:
    """DeepSeek-V4.1-Flash prices from https://api-docs.deepseek.com/quick_start/pricing,
    read on 25 December 2026. Peak hours cost double: 01:00-04:00 and 06:00-10:00 UTC,
    Monday to Friday. Chinese public holidays are off-peak, which this ignores, so on those
    days the estimate is too high, never too low.
    """
    now = now or datetime.now(UTC)
    peak = now.weekday() < 5 and (1 <= now.hour < 4 or 6 <= now.hour < 10)
    return Price(0.30, 1.20, 0.006) if peak else Price(0.15, 0.60, 0.003)


@dataclass(frozen=True)
class Service:
    """An OpenAI-compatible API. Only models with a known price can be used, because the
    budget cap can't be enforced without one."""

    base_url: str
    key_name: str
    default_model: str
    prices: dict[str, Callable[[], Price]]
    max_output: int = 2_000
    extra_body: dict = field(default_factory=dict)


OPENAI_COMPATIBLE = {
    "deepseek": Service(
        base_url="https://api.deepseek.com",
        key_name="DEEPSEEK_API_KEY",
        # The API still accepts "deepseek-chat", and serves "deepseek-flash" for it.
        default_model="deepseek-chat",
        prices={"deepseek-chat": deepseek_price, "deepseek-flash": deepseek_price},
        # deepseek-chat meant "no thinking". Say so, as newer names think by default.
        extra_body={"thinking": {"type": "disabled"}},
    ),
}


class OpenAICompatibleProvider:
    def __init__(self, name: str, model: str | None = None, client: openai.OpenAI | None = None):
        service = OPENAI_COMPATIBLE[name]
        self.name, self.model = name, model or service.default_model
        if self.model not in service.prices:
            raise ValueError(f"No price is recorded for {self.model!r}, so the budget cap couldn't "
                             f"be enforced. Known models: {', '.join(service.prices)}")
        self.price = service.prices[self.model]
        self.max_output, self._extra = service.max_output, service.extra_body
        self._client = client or openai.OpenAI(
            api_key=os.environ[service.key_name], base_url=service.base_url,
            timeout=60.0, max_retries=2)

    def chat(self, system: str, turns: list[Turn], tools: list[dict]) -> Reply:
        price = self.price()
        try:
            response = self._client.chat.completions.create(
                model=self.model, max_tokens=self.max_output, temperature=0,
                messages=[{"role": "system", "content": system}, *self._messages(turns)],
                tools=[{"type": "function", "function": {
                    "name": tool["name"], "description": tool["description"],
                    "parameters": tool["input_schema"]}} for tool in tools],
                extra_body=self._extra,
            )
        except openai.APIStatusError as error:  # After the SDK's own retries.
            raise _status_error(self.name, error.status_code) from None
        except openai.APIConnectionError:  # Includes timeouts.
            raise ProviderError(f"couldn't reach the {self.name} API") from None
        except openai.OpenAIError:
            raise ProviderError(f"the {self.name} API gave an unusable response") from None
        if not response.choices or not response.usage:
            raise ProviderError(f"the {self.name} API gave an unusable response")

        choice, usage = response.choices[0], response.usage
        details = usage.prompt_tokens_details
        tokens = Tokens(usage.prompt_tokens, usage.completion_tokens,
                        (details.cached_tokens or 0) if details else 0)
        calls = [ToolCall(call.id, call.function.name, _parse(call.function.arguments))
                 for call in choice.message.tool_calls or [] if call.type == "function"]
        stop = {"tool_calls": "tools", "stop": "end"}.get(choice.finish_reason, choice.finish_reason)
        return Reply(stop, response.model, tokens, tokens.cost(price), calls,
                     choice.message.model_dump(exclude_none=True))

    @staticmethod
    def _messages(turns: list[Turn]) -> list[dict]:
        out = []
        for turn in turns:
            if isinstance(turn, str):
                out.append({"role": "user", "content": turn})
            elif isinstance(turn, Reply):
                out.append(turn.native)
            else:  # This format has no error flag, so say it in the text.
                out += [{"role": "tool", "tool_call_id": result.call.id,
                         "content": f"Error: {result.content}" if result.is_error else result.content}
                        for result in turn]
        return out


class ClaudeProvider:
    name, max_output = "claude", 16_000
    PRICES = {"claude-opus-5-6": Price(input=4.00, output=20.00, cached_input=0.20, cache_write=5.00)}
    EFFORT = "medium"

    def __init__(self, model: str | None = None, client: anthropic.Anthropic | None = None):
        self.model = model or "claude-opus-5-6"
        if self.model not in self.PRICES:
            raise ValueError(f"No price is recorded for {self.model!r}, so the budget cap couldn't "
                             "be enforced.")
        self._client = client or anthropic.Anthropic(timeout=120.0)

    def price(self) -> Price:
        return self.PRICES[self.model]

    def chat(self, system: str, turns: list[Turn], tools: list[dict]) -> Reply:
        try:
            response = self._client.beta.messages.create(
                model=self.model, max_tokens=self.max_output, system=system,
                messages=[self._message(turn) for turn in turns],
                tools=[{**tool, "strict": True} for tool in tools],
                output_config={"effort": self.EFFORT}, cache_control={"type": "ephemeral"},
                # If a safety check declines a post, let the API retry on a recommended model.
                betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            )
        except anthropic.APIStatusError as error:
            raise _status_error(self.name, error.status_code) from None
        except anthropic.APIConnectionError:
            raise ProviderError("couldn't reach the claude API") from None
        except anthropic.AnthropicError:  # For example, credentials that can't be loaded.
            raise ProviderError("the claude credentials couldn't be used", stop_batch=True) from None

        usage = response.usage
        cached, written = usage.cache_read_input_tokens or 0, usage.cache_creation_input_tokens or 0
        tokens = Tokens(usage.input_tokens + cached + written, usage.output_tokens, cached, written)
        calls = [ToolCall(block.id, block.name, block.input)
                 for block in response.content if block.type == "tool_use"]
        stop = {"tool_use": "tools", "end_turn": "end"}.get(response.stop_reason, response.stop_reason)
        return Reply(stop, response.model, tokens, tokens.cost(self.price()), calls, response.content)

    @staticmethod
    def _message(turn: Turn) -> dict:
        if isinstance(turn, str):
            return {"role": "user", "content": turn}
        if isinstance(turn, Reply):
            return {"role": "assistant", "content": turn.native}
        return {"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": result.call.id, "content": result.content,
             "is_error": result.is_error} for result in turn]}


class MockProvider:
    """Stands in for an API so the whole loop runs with no key, network or cost.

    It repeats what the rules decided. It says nothing about how well a real model would do.
    """

    name, model, max_output = "mock", "mock", 0

    def price(self) -> Price:
        return Price(0, 0, 0)

    def chat(self, system: str, turns: list[Turn], tools: list[dict]) -> Reply:
        if len(turns) == 1:
            return self._call("check_rules", {})
        post = turns[0].split("<job_post>\n", 1)[1]
        rules = json.loads(turns[2][0].content)
        facts = {"shortlist": ("yes", "building"), "review": ("unclear", "building"),
                 "reject": ("no", "building")}[rules["decision"]]
        return self._call("record_decision", {
            "remote": facts[0], "main_work": facts[1], "years_required": None,
            "still_open": rules["decision"] != "reject",
            "evidence": [next(line for line in post.splitlines() if line.strip())],
            "reason": "Mock answer copied from the fixed rules", "decision": rules["decision"],
        })

    @staticmethod
    def _call(name: str, args: dict) -> Reply:
        return Reply("tools", "mock", Tokens(), 0.0, [ToolCall(f"mock_{name}", name, args)])


def _parse(arguments: str) -> Any:
    try:
        return json.loads(arguments)
    except (TypeError, ValueError):
        return None


def _status_error(name: str, status: int) -> ProviderError:
    if status in (401, 403):
        return ProviderError(f"the {name} API refused the credentials ({status})", stop_batch=True)
    if status == 402:
        return ProviderError(f"the {name} account has no balance left (402)", stop_batch=True)
    return ProviderError(f"{name} API error {status}")


KEYS = {**{name: service.key_name for name, service in OPENAI_COMPATIBLE.items()},
        "claude": "ANTHROPIC_API_KEY"}
Mode = Literal["auto", "deepseek", "claude", "mock", "rules"]
MODES = ["auto", *KEYS, "mock", "rules"]


def make_provider(mode: str = "auto", model: str | None = None) -> tuple[Provider | None, str | None]:
    """Return (provider, why there isn't one). "auto" takes the first provider with a key."""
    if mode == "rules":
        return None, None
    if mode == "mock":
        return MockProvider(), None
    names = list(KEYS) if mode == "auto" else [mode]
    name = next((n for n in names if os.environ.get(KEYS[n], "").strip()), None)
    if name is None:
        return None, f"no API key found ({' or '.join(KEYS[n] for n in names)})"
    if name == "claude":
        return ClaudeProvider(model), None
    return OpenAICompatibleProvider(name, model), None
