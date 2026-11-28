"""LM Studio client. The only place that talks to the model.

call_json() never raises: it returns (parsed_model | None, meta). None means the caller
must route the complaint to needs_review.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Type, TypeVar

import httpx
from openai import OpenAI
from pydantic import BaseModel, ValidationError

from app.config import settings

T = TypeVar("T", bound=BaseModel)

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


@dataclass
class CallMeta:
    model: str = ""
    latency_ms: int = 0
    attempts: int = 0
    raw: str = ""
    error: str | None = None
    used_schema: bool = True
    extra: dict = field(default_factory=dict)


def _client(timeout: float | None = None) -> OpenAI:
    s = settings()["llm"]
    return OpenAI(base_url=s["base_url"], api_key="lm-studio", timeout=timeout or s["timeout_s"], max_retries=0)


def server_status(timeout: float = 3.0) -> dict:
    """{'ok': bool, 'models': [...], 'error': str|None}. Fast, never raises."""
    url = settings()["llm"]["base_url"].rstrip("/") + "/models"
    try:
        r = httpx.get(url, timeout=timeout)
        r.raise_for_status()
        models = [m["id"] for m in r.json().get("data", [])]
        return {"ok": True, "models": models, "error": None}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "models": [], "error": f"{type(e).__name__}: {e}"}


def active_model() -> str:
    m = settings()["llm"]["model"]
    if m:
        return m
    st = server_status()
    # skip embedding models LM Studio may list
    chat = [x for x in st["models"] if "embed" not in x.lower()]
    return chat[0] if chat else ""


def extract_json(text: str) -> str:
    """Best-effort: strip code fences / thinking tags and take the outermost {...}."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    text = _FENCE.sub("", text.strip())
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 and end > start else text


def _schema_format(schema: Type[BaseModel]) -> dict:
    return {
        "type": "json_schema",
        "json_schema": {"name": schema.__name__, "strict": True, "schema": schema.model_json_schema()},
    }


def call_json(
    messages: list[dict],
    schema: Type[T],
    max_tokens: int = 400,
    model: str | None = None,
) -> tuple[T | None, CallMeta]:
    s = settings()["llm"]
    meta = CallMeta(model=model or active_model())
    if not meta.model:
        meta.error = "LM Studio is not reachable or no model is loaded"
        return None, meta

    client = _client()
    attempts_allowed = 1 + int(s.get("max_retries_invalid_json", 1))
    msgs = list(messages)
    t0 = time.perf_counter()
    for attempt in range(attempts_allowed):
        meta.attempts = attempt + 1
        kwargs = dict(model=meta.model, messages=msgs, temperature=s["temperature"], max_tokens=max_tokens)
        try:
            if meta.used_schema:
                kwargs["response_format"] = _schema_format(schema)
            resp = client.chat.completions.create(**kwargs)
        except Exception as e:  # noqa: BLE001
            # Some loaded models/servers reject json_schema; retry once without it.
            if meta.used_schema and "response_format" in str(e).lower():
                meta.used_schema = False
                continue
            meta.error = f"{type(e).__name__}: {e}"
            break
        raw = (resp.choices[0].message.content or "").strip()
        meta.raw = raw
        try:
            obj = schema.model_validate_json(extract_json(raw))
            meta.latency_ms = int((time.perf_counter() - t0) * 1000)
            meta.error = None
            return obj, meta
        except (ValidationError, json.JSONDecodeError, ValueError) as e:
            meta.error = f"invalid JSON: {str(e)[:300]}"
            msgs = msgs + [
                {"role": "assistant", "content": raw[:2000]},
                {"role": "user", "content": "The previous answer was not valid JSON for the schema. Reply with JSON only."},
            ]
    meta.latency_ms = int((time.perf_counter() - t0) * 1000)
    return None, meta


def complete_text(prompt: str, max_tokens: int = 40, model: str | None = None) -> tuple[str, CallMeta]:
    """Plain completion used by the connection check and warm-up. Never raises."""
    meta = CallMeta(model=model or active_model())
    t0 = time.perf_counter()
    try:
        resp = _client().chat.completions.create(
            model=meta.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=max_tokens,
        )
        out = resp.choices[0].message.content or ""
        meta.extra["usage"] = getattr(resp, "usage", None) and resp.usage.model_dump()
    except Exception as e:  # noqa: BLE001
        out, meta.error = "", f"{type(e).__name__}: {e}"
    meta.latency_ms = int((time.perf_counter() - t0) * 1000)
    return out, meta
