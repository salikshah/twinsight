from __future__ import annotations

import json

import pytest

from twinsight.gate import integrity
from twinsight.runner.client import TIERS, BudgetExceeded, Runner


class Flaky:
    """Raises a given number of times, then returns a canned completion."""

    def __init__(self, failures: int, error: Exception, payload: dict | None = None):
        self.failures = failures
        self.error = error
        self.payload = payload or _payload()
        self.calls = 0
        self.chat = self

    @property
    def completions(self):
        return self

    def create(self, **body):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error
        return _Model(self.payload)


class _Model:
    def __init__(self, payload: dict):
        self._payload = payload

    def model_dump(self) -> dict:
        return self._payload


def _payload(answer="yes", model="anthropic/claude-sonnet-5.5",
             usage=None, content=None) -> dict:
    return {
        "model": model,
        "provider": "Amazon Bedrock",
        "choices": [{"message": {"content": content if content is not None
                                 else json.dumps({"answer": answer})},
                     "finish_reason": "stop"}],
        "usage": usage if usage is not None else {"prompt_tokens": 1800,
                                                  "completion_tokens": 20},
    }


TASK = {"id": "t1", "image": "x.png", "instruction": "Is it enabled?",
        "image_size": [1280, 720], "ask": "Continue"}


@pytest.fixture()
def task(tmp_path):
    p = tmp_path / "x.png"
    p.write_bytes(b"\x89PNG fake")
    return dict(TASK, image=str(p))


def _runner(tmp_path, fake, **kw):
    return Runner(tmp_path / "cache", api_key="test", client_factory=lambda: fake,
                  retry_sleep=0, **kw)


def test_recovers_from_transient_429(tmp_path, task):
    fake = Flaky(2, Exception("429 rate limited"))
    r = _runner(tmp_path, fake)
    rec = r.ask(TIERS["frontier_anthropic"], task)
    assert rec["pred"] == "yes"
    assert fake.calls == 3


def test_gives_up_after_retries_and_says_so(tmp_path, task):
    fake = Flaky(99, Exception("502 bad gateway"))
    r = _runner(tmp_path, fake, retries=3)
    with pytest.raises(RuntimeError, match="failed after 3 attempts"):
        r.ask(TIERS["frontier_anthropic"], task)


def test_malformed_json_is_a_category_not_a_crash(tmp_path, task):
    fake = Flaky(0, Exception(), _payload(content="<<<not json at all>>>"))
    rec = _runner(tmp_path, fake).ask(TIERS["frontier_anthropic"], task)
    assert rec["pred"] == "unparseable"


def test_substituted_model_is_recorded_and_fails_the_gate(tmp_path, task):
    fake = Flaky(0, Exception(), _payload(model="anthropic/claude-haiku-5.5"))
    rec = _runner(tmp_path, fake).ask(TIERS["frontier_anthropic"], task)
    assert rec["served_model"] == "anthropic/claude-haiku-5.5"
    assert integrity([rec])["served_drift"] == 1


def test_routing_suffix_is_not_drift(tmp_path, task):
    fake = Flaky(0, Exception(), _payload(model="anthropic/claude-sonnet-5.5:free"))
    rec = _runner(tmp_path, fake).ask(TIERS["frontier_anthropic"], task)
    assert integrity([rec])["served_drift"] == 0


def test_budget_stops_before_the_call_and_keeps_cache(tmp_path, task):
    fake = Flaky(0, Exception(), _payload(usage={"prompt_tokens": 900_000,
                                                 "completion_tokens": 1000}))
    r = _runner(tmp_path, fake, max_usd=0.5)
    r.ask(TIERS["frontier_anthropic"], task)          # ~$1.81, over budget
    assert r.estimated_usd > 0.5
    # A cached result stays free (CLI contract); only a new call is blocked.
    assert r.ask(TIERS["frontier_anthropic"], task)["cached"] is True
    other = tmp_path / "y.png"
    other.write_bytes(b"different-image-bytes")
    with pytest.raises(BudgetExceeded):
        r.ask(TIERS["frontier_anthropic"], dict(task, id="t2", image=str(other)))
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1


def test_cache_prevents_a_second_paid_call(tmp_path, task):
    fake = Flaky(0, Exception())
    r = _runner(tmp_path, fake)
    first = r.ask(TIERS["frontier_anthropic"], task)
    second = r.ask(TIERS["frontier_anthropic"], task)
    assert fake.calls == 1
    assert second["cached"] is True
    assert first["pred"] == second["pred"]


def test_zero_usage_is_treated_as_missing(tmp_path, task):
    fake = Flaky(0, Exception(), _payload(usage={}))
    rec = _runner(tmp_path, fake).ask(TIERS["frontier_anthropic"], task)
    assert integrity([rec])["missing_usage"] == 1


def test_a_fatal_error_is_not_retried(tmp_path, task):
    """A bad key will not fix itself: one call, then fail."""
    fake = Flaky(99, Exception("401 invalid api key"))
    r = _runner(tmp_path, fake, retries=3)
    with pytest.raises(RuntimeError, match="failed after 1 attempt"):
        r.ask(TIERS["frontier_anthropic"], task)
    assert fake.calls == 1


def test_no_sleep_after_the_final_attempt(tmp_path, task, monkeypatch):
    import twinsight.runner.client as client_mod
    slept: list[float] = []
    monkeypatch.setattr(client_mod.time, "sleep", lambda s: slept.append(s))
    fake = Flaky(99, Exception("503 service unavailable"))
    r = Runner(tmp_path / "cache", api_key="test", client_factory=lambda: fake,
               retries=3, retry_sleep=1.0)
    with pytest.raises(RuntimeError, match="failed after 3 attempts"):
        r.ask(TIERS["frontier_anthropic"], task)
    assert fake.calls == 3
    assert slept == [1.0, 2.0]
