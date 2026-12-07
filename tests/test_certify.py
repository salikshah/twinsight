"""Certificate issuance: canonical config hashing must match the Sancho-side
verifier (scripts/verify-certificate.mjs) byte-for-byte on shared inputs,
and non-passing gates must be refused."""
import argparse
import base64
import hashlib
import json

import pytest

from twinsight.certify import build_certificate, canonical_dumps, config_hash


def _verdict(status="pass", failing=0):
    return {
        "schema": "twinsight.gate/1",
        "status": status,
        "tolerance": 0.03,
        "run": "demo",
        "dataset": {"name": "twinsight-v0.3", "n_pairs": 240, "digest": "abc123digest"},
        "counts": {"checks": 37, "failing": failing},
    }


def test_config_hash_matches_literal_canonical_form():
    # Independently computed expectation: canonical form is '{"a":2,"b":1}'.
    expected = hashlib.sha256(b'{"a":2,"b":1}').hexdigest()
    assert config_hash({"b": 1, "a": 2}) == expected
    assert config_hash({"a": 2, "b": 1}) == expected  # key order-insensitive


def test_build_certificate_unsigned():
    cert = build_certificate(_verdict(), {"asr": "fixture"}, expires_days=365,
                             issued_at="2026-12-08T00:00:00Z")
    assert cert["version"] == 1 and cert["product"] == "sancho"
    assert cert["gate"]["counts"] == {"checks": 37, "failing": 0}
    assert cert["gate"]["dataset"]["digest"] == "abc123digest"
    assert cert["configHash"] == config_hash({"asr": "fixture"})
    assert cert["issuedAt"] == "2026-12-08T00:00:00Z"
    assert cert["expiresAt"] == "2027-12-08T00:00:00Z"
    assert cert["signatures"] == []


def test_build_certificate_signed_with_fake_signer():
    fake = lambda payload: base64.b64encode(hashlib.sha256(payload).digest()).decode()
    cert = build_certificate(_verdict(), {"asr": "fixture"}, key_id="test-key",
                             signer=fake, issued_at="2026-12-08T00:00:00Z")
    assert len(cert["signatures"]) == 1
    sig = cert["signatures"][0]
    assert sig["alg"] == "Ed25519" and sig["keyId"] == "test-key"
    unsigned = {k: v for k, v in cert.items() if k != "signatures"}
    assert sig["value"] == fake(canonical_dumps(unsigned).encode("utf-8"))


def test_build_certificate_refuses_fail_gate():
    with pytest.raises(ValueError, match="not pass"):
        build_certificate(_verdict(status="fail"), {})


def test_build_certificate_refuses_failing_checks():
    with pytest.raises(ValueError, match="failing"):
        build_certificate(_verdict(failing=2), {})


def test_cmd_certify_writes_and_refuses(tmp_path):
    from twinsight.__main__ import cmd_certify

    gate = tmp_path / "gate.json"
    config = tmp_path / "config.json"
    out = tmp_path / "cert.json"
    config.write_text(json.dumps({"asr": "fixture"}), encoding="utf-8")

    gate.write_text(json.dumps(_verdict(status="fail")), encoding="utf-8")
    ns = argparse.Namespace(gate=str(gate), config=str(config), out=str(out),
                            sign_key=None, key_id="test", expires_days=365)
    assert cmd_certify(ns) == 1
    assert not out.exists()

    gate.write_text(json.dumps(_verdict()), encoding="utf-8")
    assert cmd_certify(ns) == 0
    cert = json.loads(out.read_text(encoding="utf-8"))
    assert cert["gate"]["status"] == "pass"
    assert cert["configHash"] == config_hash({"asr": "fixture"})
