"""Model providers for Helios.

No model lock-in, in the Hermes spirit: any OpenAI-compatible endpoint
(Nous Portal, OpenRouter, OpenAI, Ollama, LM Studio, vLLM, ...) or the
native Anthropic API. Selection is env-driven; see `get_provider`.

The Agent loop speaks OpenAI chat format internally. The Anthropic
provider translates at the boundary so the loop stays uniform.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import httpx

DEFAULT_TIMEOUT = 180.0
MAX_TOKENS = 4096


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: Dict[str, Any]


@dataclass
class Reply:
    """Normalized model reply, provider-agnostic."""

    content: str = ""
    tool_calls: List[ToolCall] = field(default_factory=list)

    def to_assistant_message(self) -> Dict[str, Any]:
        """Render as an OpenAI-format assistant message for history."""
        msg: Dict[str, Any] = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            msg["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.name,
                        "arguments": json.dumps(tc.arguments),
                    },
                }
                for tc in self.tool_calls
            ]
        return msg


class ProviderError(RuntimeError):
    pass


class Provider:
    """Base class. Subclasses implement `chat`."""

    name = "base"
    model = ""

    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Reply:
        raise NotImplementedError


class OpenAICompatProvider(Provider):
    """Any endpoint speaking the OpenAI /chat/completions dialect."""

    def __init__(self, base_url: str, api_key: str, model: str, name: str = "openai-compat"):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.name = name

    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Reply:
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": MAX_TOKENS,
        }
        if tools:
            payload["tools"] = tools
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        resp = httpx.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers,
            timeout=DEFAULT_TIMEOUT,
        )
        if resp.status_code != 200:
            raise ProviderError(f"{self.name} HTTP {resp.status_code}: {resp.text[:500]}")
        data = resp.json()
        try:
            message = data["choices"][0]["message"]
        except (KeyError, IndexError) as exc:
            raise ProviderError(f"{self.name} unexpected response shape: {data}") from exc

        reply = Reply(content=message.get("content") or "")
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {"_raw": fn.get("arguments")}
            reply.tool_calls.append(ToolCall(id=tc.get("id", ""), name=fn.get("name", ""), arguments=args))
        return reply


class AnthropicProvider(Provider):
    """Native Anthropic Messages API, translated to/from OpenAI format."""

    name = "anthropic"

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    @staticmethod
    def _convert_tools(tools: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        out = []
        for t in tools:
            fn = t.get("function", {})
            out.append(
                {
                    "name": fn.get("name", ""),
                    "description": fn.get("description", ""),
                    "input_schema": fn.get("parameters", {"type": "object", "properties": {}}),
                }
            )
        return out

    @staticmethod
    def _convert_messages(messages: List[Dict[str, Any]]) -> Tuple[Optional[str], List[Dict[str, Any]]]:
        system: Optional[str] = None
        converted: List[Dict[str, Any]] = []
        for msg in messages:
            role = msg["role"]
            if role == "system":
                system = msg["content"] if system is None else system + "\n\n" + msg["content"]
            elif role == "user":
                converted.append({"role": "user", "content": msg["content"]})
            elif role == "assistant":
                blocks: List[Dict[str, Any]] = []
                if msg.get("content"):
                    blocks.append({"type": "text", "text": msg["content"]})
                for tc in msg.get("tool_calls") or []:
                    fn = tc.get("function", {})
                    try:
                        args = json.loads(fn.get("arguments") or "{}")
                    except json.JSONDecodeError:
                        args = {}
                    blocks.append(
                        {
                            "type": "tool_use",
                            "id": tc.get("id", ""),
                            "name": fn.get("name", ""),
                            "input": args,
                        }
                    )
                converted.append({"role": "assistant", "content": blocks or [{"type": "text", "text": ""}]})
            elif role == "tool":
                block = {
                    "type": "tool_result",
                    "tool_use_id": msg.get("tool_call_id", ""),
                    "content": msg.get("content", ""),
                }
                # Anthropic wants consecutive tool results merged in one user turn.
                if converted and converted[-1]["role"] == "user" and isinstance(converted[-1]["content"], list):
                    converted[-1]["content"].append(block)
                else:
                    converted.append({"role": "user", "content": [block]})
        return system, converted

    def chat(self, messages: List[Dict[str, Any]], tools: Optional[List[Dict[str, Any]]] = None) -> Reply:
        system, converted = self._convert_messages(messages)
        payload: Dict[str, Any] = {
            "model": self.model,
            "max_tokens": MAX_TOKENS,
            "messages": converted,
        }
        if system:
            payload["system"] = system
        if tools:
            payload["tools"] = self._convert_tools(tools)

        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            json=payload,
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json",
            },
            timeout=DEFAULT_TIMEOUT,
        )
        if resp.status_code != 200:
            raise ProviderError(f"anthropic HTTP {resp.status_code}: {resp.text[:500]}")
        data = resp.json()

        reply = Reply()
        for block in data.get("content", []):
            if block.get("type") == "text":
                reply.content += block.get("text", "")
            elif block.get("type") == "tool_use":
                reply.tool_calls.append(
                    ToolCall(id=block.get("id", ""), name=block.get("name", ""), arguments=block.get("input") or {})
                )
        return reply


# Provider registry: (env key, factory). First env var found wins unless
# --provider/HELIOS_PROVIDER forces a choice.
_PRESETS = {
    "custom": {
        "env": "HELIOS_API_KEY",
        "base_url": lambda: os.environ.get("HELIOS_BASE_URL", "http://localhost:11434/v1"),
        "default_model": "llama3.1",
    },
    "nous": {
        "env": "NOUS_API_KEY",
        "base_url": lambda: "https://inference-api.nousresearch.com/v1",
        "default_model": "Hermes-4-405B",
    },
    "openrouter": {
        "env": "OPENROUTER_API_KEY",
        "base_url": lambda: "https://openrouter.ai/api/v1",
        "default_model": "anthropic/claude-sonnet-4.5",
    },
    "openai": {
        "env": "OPENAI_API_KEY",
        "base_url": lambda: "https://api.openai.com/v1",
        "default_model": "gpt-4o",
    },
}

_DETECTION_ORDER = ["custom", "nous", "openrouter", "openai"]


def get_provider(provider: Optional[str] = None, model: Optional[str] = None) -> Provider:
    """Build a provider from explicit args or environment.

    Priority: explicit `provider` arg > HELIOS_PROVIDER env > first API key
    found in order custom (HELIOS_API_KEY+HELIOS_BASE_URL), nous,
    openrouter, openai, anthropic. `model`/HELIOS_MODEL overrides the
    preset default model.
    """
    choice = (provider or os.environ.get("HELIOS_PROVIDER") or "").strip().lower()
    model = model or os.environ.get("HELIOS_MODEL")

    if choice == "anthropic" or (not choice and os.environ.get("ANTHROPIC_API_KEY") and not _first_preset_with_key()):
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise ProviderError("ANTHROPIC_API_KEY is not set")
        return AnthropicProvider(api_key=key, model=model or "claude-sonnet-4-5")

    if not choice:
        choice = _first_preset_with_key() or ""
        if not choice:
            raise ProviderError(
                "No model provider configured. Set one of: HELIOS_API_KEY (+HELIOS_BASE_URL), "
                "NOUS_API_KEY, OPENROUTER_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY."
            )

    preset = _PRESETS.get(choice)
    if preset is None:
        raise ProviderError(f"Unknown provider '{choice}'. Options: {', '.join(_PRESETS)} or anthropic.")
    api_key = os.environ.get(preset["env"], "")
    if not api_key and choice != "custom":
        raise ProviderError(f"{preset['env']} is not set (required for provider '{choice}').")
    return OpenAICompatProvider(
        base_url=preset["base_url"](),
        api_key=api_key,
        model=model or preset["default_model"],
        name=choice,
    )


def _first_preset_with_key() -> Optional[str]:
    for name in _DETECTION_ORDER:
        if os.environ.get(_PRESETS[name]["env"]):
            return name
    return None
