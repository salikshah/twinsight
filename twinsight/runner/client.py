from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .prompts import build_prompt, parse_answer

API_BASE = "https://openrouter.ai/api/v1"


@dataclass(frozen=True)
class Tier:
    key: str
    model: str
    provider_tag: str
    provider_slug: str
    supports_temperature: bool
    note: str

    @property
    def label(self) -> str:
        return f"{self.model} @ {self.provider_tag}"


# Verified against openrouter /models/<id>/endpoints on 2026-12-02.
TIERS: dict[str, Tier] = {
    t.key: t
    for t in (
        Tier("frontier_anthropic", "anthropic/claude-sonnet-5.5", "anthropic",
             "anthropic", False, "no temperature param on this endpoint"),
        Tier("frontier_openai", "openai/gpt-6.2-sol", "openai",
             "openai", False, "seed supported, temperature is not"),
        Tier("fast_google", "google/gemini-3.8-flash", "google-vertex/global",
             "google-vertex", True, "cheapest with deterministic seed"),
        Tier("open_weight", "qwen/qwen3-vl-235b-a22b-instruct", "deepinfra/fp8",
             "deepinfra", True, "open weights, fp8"),
        Tier("gui_specialist", "bytedance/ui-tars-1.5-7b", "parasail/bf16",
             "parasail", True, "purpose-built GUI grounding model"),
    )
}


# USD per 1M tokens (prompt, completion), read from the live catalog 2026-12-02.
PRICING = {
    "anthropic/claude-sonnet-5.5": (2.0, 10.0),
    "openai/gpt-6.2-sol": (2.0, 10.0),
    "google/gemini-3.8-flash": (0.825, 4.125),
    "qwen/qwen3-vl-235b-a22b-instruct": (0.21, 1.90),
    "bytedance/ui-tars-1.5-7b": (0.10, 0.20),
}


def call_cost(model: str, usage: dict | None) -> float:
    if not usage:
        return 0.0
    pin, pout = PRICING.get(model, (0.0, 0.0))
    return (usage.get("prompt_tokens", 0) * pin
            + usage.get("completion_tokens", 0) * pout) / 1_000_000


class BudgetExceeded(RuntimeError):
    pass


_RETRYABLE_NAMES = {"APIConnectionError", "APITimeoutError", "RateLimitError",
                    "InternalServerError", "ServiceUnavailableError"}
_RETRYABLE_TEXT = ("429", "rate limit", "timeout", "timed out", "connection",
                   "500", "502", "503", "504")


def _retryable(exc: Exception) -> bool:
    """True for failures a retry can fix. A bad key, a bad request or a rejected
    model fails at once instead of spending the budget three times over."""
    status = getattr(exc, "status_code", None) or getattr(exc, "status", None)
    if isinstance(status, int):
        return status in {408, 409, 425, 429} or status >= 500
    if type(exc).__name__ in _RETRYABLE_NAMES:
        return True
    text = str(exc).lower()
    return any(token in text for token in _RETRYABLE_TEXT)


def _cache_key(tier: Tier, prompt: str, image_bytes: bytes) -> str:
    h = hashlib.sha256()
    h.update(tier.label.encode())
    h.update(prompt.encode())
    h.update(image_bytes)
    return h.hexdigest()[:32]


class Runner:
    """OpenRouter runner with provider pinning, disk cache and honest provenance.

    Every call records which provider actually served it: an unpinned slug can
    silently change weights mid-sweep, which would invalidate the comparison.
    """

    def __init__(self, cache_dir: Path, api_key: str | None = None,
                 timeout: float = 90.0, retries: int = 3, max_usd: float | None = None,
                 client_factory=None, retry_sleep: float = 1.5,
                 dataset_dir: Path | None = None):
        self.dataset_dir = Path(dataset_dir) if dataset_dir else None
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        self.timeout = timeout
        self.retries = retries
        self.max_usd = max_usd
        self.client_factory = client_factory
        self.retry_sleep = retry_sleep
        self.spent_usd = 0.0
        self.calls = 0

    def _client(self):
        """Injection point: tests replace this with a fake that raises 429, returns
        malformed JSON or substitutes the served model."""
        if self.client_factory is not None:
            return self.client_factory()
        from openai import OpenAI

        return OpenAI(base_url=API_BASE, api_key=self.api_key, timeout=self.timeout)

    @property
    def estimated_usd(self) -> float:
        return round(self.spent_usd, 4)

    def available(self) -> bool:
        return bool(self.api_key)

    def _post(self, tier: Tier, prompt: str, b64: str) -> dict:
        client = self._client()
        body = {
            "model": tier.model,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url",
                     "image_url": {"url": f"data:image/png;base64,{b64}"}},
                ],
            }],
            "max_tokens": 300,
            "extra_body": {
                "provider": {
                    "only": [tier.provider_slug],
                    "allow_fallbacks": False,
                    "sort": "price",
                },
            },
        }
        if tier.supports_temperature:
            body["temperature"] = 0
            body["seed"] = 7
        last = None
        for attempt in range(self.retries):
            try:
                return client.chat.completions.create(**body).model_dump()
            except Exception as exc:  # noqa: BLE001 - re-raised below with the tier
                last = exc
                if not _retryable(exc) or attempt == self.retries - 1:
                    break
                if self.retry_sleep:
                    time.sleep(self.retry_sleep * (attempt + 1))
        tries = attempt + 1
        raise RuntimeError(f"{tier.model} failed after {tries} "
                           f"attempt{'s' if tries != 1 else ''}: {last}")

    def ask(self, tier: Tier, task: dict) -> dict:
        image_path = Path(task["image"])
        if not image_path.is_absolute():
            image_path = (self.dataset_dir or Path.cwd()) / image_path
        image = image_path.read_bytes()
        prompt = build_prompt(task)
        key = _cache_key(tier, prompt, image)
        cached = self.cache_dir / f"{key}.json"
        if cached.exists():
            rec = json.loads(cached.read_text())
            rec["cached"] = True
            return rec
        if self.max_usd is not None and self.spent_usd >= self.max_usd:
            raise BudgetExceeded(
                f"budget of ${self.max_usd:.2f} reached after ${self.spent_usd:.2f} "
                f"and {self.calls} calls; cached results are kept, raise --max-usd to continue")

        started = time.time()
        b64 = base64.b64encode(image).decode()
        payload = self._post(tier, prompt, b64)
        latency = int((time.time() - started) * 1000)
        usage = payload.get("usage")
        self.spent_usd += call_cost(tier.model, usage)
        self.calls += 1
        choice = (payload.get("choices") or [{}])[0]
        raw = (choice.get("message") or {}).get("content") or ""
        rec = {
            "task_id": task["id"],
            "tier": tier.key,
            "requested_model": tier.model,
            "provider_pin": tier.provider_slug,
            "served_model": payload.get("model"),
            "served_provider": payload.get("provider"),
            "raw": raw,
            "pred": parse_answer(raw, task.get("answer_type")),
            "usage": usage,
            "latency_ms": latency,
            "finish_reason": choice.get("finish_reason"),
            "cached": False,
        }
        cached.write_text(json.dumps(rec, indent=2))
        return rec


class Synthetic:
    """Offline stand-in used only to exercise the pipeline. Never reported as a
    model result: the report marks any synthetic run as SYNTHETIC."""

    name = "synthetic"

    def __init__(self, behaviour: str):
        self.behaviour = behaviour

    def _rng(self, task: dict) -> float:
        h = hashlib.sha256(f"{task['id']}".encode()).hexdigest()
        return int(h[:8], 16) / 0xFFFFFFFF

    def ask(self, tier, task: dict) -> dict:
        gt = task["ground_truth"]
        prop = task["property"]
        r = self._rng(task)
        v = task["variant"]
        pred = gt

        if self.behaviour == "prior_biased":
            if task["answer_type"] == "binary":
                pred = "yes" if gt == "no" else ("no" if r > 0.85 else gt)
            elif task["answer_type"] == "count" and v == "twin":
                pred = str(max(0, int(gt) - 2))
        elif self.behaviour == "blind":
            pred = {"binary": "yes" if r < 0.5 else "no",
                    "count": str(5 + int(r * 4)),
                    "label": "unable"}[task["answer_type"]]
        else:  # grounded
            if v == "twin" and r < 0.45:
                pred = {"affordance_state": "yes", "modal_occlusion": "yes",
                        "scroll_dependence": "yes"}.get(prop, pred)
            if v == "base" and r > 0.93:
                pred = "unparseable"

        return {"task_id": task["id"], "tier": getattr(tier, "key", "synthetic"),
                "pred": pred, "raw": json.dumps({"answer": pred}),
                "served_model": None, "served_provider": None, "usage": None,
                "latency_ms": 0, "finish_reason": "synthetic", "cached": False}


def manifest(meta: dict, engines: list[str], n_tasks: int, tiers: list, spent: float,
             synthetic: bool) -> dict:
    """Everything needed to reproduce or audit a run without reading the code."""
    import platform

    from .. import __version__

    return {
        "schema": "twinsight.run/1",
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "twinsight_version": __version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "dataset": {"name": meta.get("name"), "digest": meta.get("digest"),
                    "n_pairs": meta.get("n_pairs"), "n_images": meta.get("n_images")},
        "n_tasks": n_tasks,
        "engines": engines,
        "synthetic": synthetic,
        "tiers": [{"key": t.key, "model": t.model, "provider": t.provider_slug,
                   "temperature": 0 if t.supports_temperature else None,
                   "note": t.note} for t in tiers],
        "estimated_usd": round(spent, 4),
    }


def dump_tiers() -> str:
    return json.dumps({k: asdict(v) for k, v in TIERS.items()}, indent=2)
