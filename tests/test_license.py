import os
import sys
import tempfile
import base64
import json
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization

TEST_PRIVATE = Ed25519PrivateKey.generate()
TEST_PUBLIC_PEM = TEST_PRIVATE.public_key().public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo,
)

import core.license as lic

lic.PUBLIC_KEY_PEM = TEST_PUBLIC_PEM


def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _make_key(payload: dict) -> str:
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode()
    signature = TEST_PRIVATE.sign(payload_bytes)
    return f"REELIO1.{_b64url(payload_bytes)}.{_b64url(signature)}"


def _cleanup_device_file(license_id: str):
    f = Path.home() / ".reelio" / f"devices_{license_id}.json"
    if f.exists():
        f.unlink()


def test_valid_key():
    payload = {
        "v": 1,
        "id": "TEST-1",
        "name": "Test User",
        "email_hash": "x",
        "issued": date.today().isoformat(),
        "expires": (date.today() + timedelta(days=365)).isoformat(),
        "tier": "pro",
        "devices": 3,
    }
    key = _make_key(payload)
    try:
        result = lic.verify_and_register(key)
        assert result["valid"] is True, result
        assert result["payload"]["id"] == "TEST-1"
        assert result["device_registered"] is True
        print("  test_valid_key: PASSED")
    finally:
        _cleanup_device_file("TEST-1")


def test_expired_key():
    payload = {
        "v": 1,
        "id": "TEST-EXP",
        "name": "Old User",
        "email_hash": "x",
        "issued": (date.today() - timedelta(days=400)).isoformat(),
        "expires": (date.today() - timedelta(days=1)).isoformat(),
        "tier": "pro",
        "devices": 3,
    }
    key = _make_key(payload)
    result = lic.verify_and_register(key)
    assert result["valid"] is False and result["reason"] == "expired", result
    print("  test_expired_key: PASSED")


def test_bad_signature():
    payload = {
        "v": 1,
        "id": "TEST-3",
        "name": "Test User",
        "email_hash": "x",
        "issued": date.today().isoformat(),
        "expires": (date.today() + timedelta(days=365)).isoformat(),
        "tier": "pro",
        "devices": 3,
    }
    key = _make_key(payload)
    head, b64payload, b64sig = key.split(".")
    flipped = ("A" if b64sig[0] != "A" else "B") + b64sig[1:]
    bad = f"{head}.{b64payload}.{flipped}"
    result = lic.verify(bad)
    assert result["valid"] is False and result["reason"] == "bad_signature", result
    print("  test_bad_signature: PASSED")


def test_wrong_prefix():
    payload = {
        "v": 1,
        "id": "TEST-4",
        "name": "Test User",
        "email_hash": "x",
        "issued": date.today().isoformat(),
        "expires": (date.today() + timedelta(days=365)).isoformat(),
        "tier": "pro",
        "devices": 3,
    }
    key = _make_key(payload)
    _, b64payload, b64sig = key.split(".")
    bad = f"WRONG1.{b64payload}.{b64sig}"
    result = lic.verify(bad)
    assert result["valid"] is False and result["reason"] == "format", result
    print("  test_wrong_prefix: PASSED")


def test_device_limit():
    original_max = lic.MAX_DEVICES
    original_mid = lic._machine_id
    try:
        lic.MAX_DEVICES = 1
        _cleanup_device_file("TEST-2")
        payload = {
            "v": 1,
            "id": "TEST-2",
            "name": "Test User",
            "email_hash": "x",
            "issued": date.today().isoformat(),
            "expires": (date.today() + timedelta(days=365)).isoformat(),
            "tier": "pro",
            "devices": 1,
        }
        key = _make_key(payload)
        r1 = lic.verify_and_register(key)
        assert r1["valid"] is True, r1
        lic._machine_id = lambda: "other-machine"
        try:
            r2 = lic.verify_and_register(key)
            assert r2["valid"] is False and r2["reason"] == "device_limit", r2
        finally:
            lic._machine_id = original_mid
        print("  test_device_limit: PASSED")
    finally:
        lic.MAX_DEVICES = original_max
        _cleanup_device_file("TEST-2")


def test_malformed_key():
    r1 = lic.verify("REELIO1.only-two-parts")
    assert r1["valid"] is False and r1["reason"] == "format", r1
    r2 = lic.verify("REELIO1.!!!.!!!")
    assert r2["valid"] is False and (
        r2["reason"] == "bad_signature" or r2["reason"].startswith("error:")
    ), r2
    print("  test_malformed_key: PASSED")


def main():
    test_valid_key()
    test_expired_key()
    test_bad_signature()
    test_wrong_prefix()
    test_device_limit()
    test_malformed_key()
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
