import json
import base64
import hashlib
import platform
import subprocess
from datetime import date, datetime
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization

PUBLIC_KEY_PEM = b"""-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAjnA3GELkIxc3d4AsXOkmcO9GAQyrAOV4ZIqtSIJTVjY=
-----END PUBLIC KEY-----"""

PREFIX = "REELIO1"
MAX_DEVICES = 3


def _b64url_decode(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    return base64.urlsafe_b64decode(s + pad)


def _machine_id() -> str:
    try:
        r = subprocess.run(
            ["reg", "query", r"HKLM\SOFTWARE\Microsoft\Cryptography", "/v", "MachineGuid"],
            capture_output=True,
            text=True,
        )
        tokens = r.stdout.split()
        guid = tokens[-1] if tokens else "unknown"
    except Exception:
        guid = "unknown"
    hostname = platform.node()
    return hashlib.sha256(f"{guid}|{hostname}".encode()).hexdigest()[:32]


def verify(key: str) -> dict:
    try:
        parts = key.strip().split(".")
        if len(parts) != 3:
            return {"valid": False, "reason": "format", "payload": None}
        if parts[0] != PREFIX:
            return {"valid": False, "reason": "format", "payload": None}
        payload_bytes = _b64url_decode(parts[1])
        signature = _b64url_decode(parts[2])
        pub = serialization.load_pem_public_key(PUBLIC_KEY_PEM)
        pub.verify(signature, payload_bytes)
        payload = json.loads(payload_bytes)
        try:
            expires = date.fromisoformat(payload["expires"])
        except Exception:
            return {"valid": False, "reason": "bad_payload", "payload": payload}
        if expires < date.today():
            return {"valid": False, "reason": "expired", "payload": payload}
        return {
            "valid": True,
            "reason": "ok",
            "payload": payload,
            "machine": _machine_id(),
        }
    except InvalidSignature:
        return {"valid": False, "reason": "bad_signature", "payload": None}
    except Exception as e:
        return {"valid": False, "reason": f"error:{type(e).__name__}", "payload": None}


def _device_file(license_id: str) -> Path:
    d = Path.home() / ".reelio"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"devices_{license_id}.json"


def check_device(license_id: str) -> dict:
    mid = _machine_id()
    path = _device_file(license_id)
    devices = []
    if path.exists():
        try:
            devices = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            devices = []
        if not isinstance(devices, list):
            devices = []
    if mid in devices:
        return {"allowed": True, "registered": len(devices), "existing": True}
    if len(devices) < MAX_DEVICES:
        devices.append(mid)
        path.write_text(json.dumps(devices), encoding="utf-8")
        return {"allowed": True, "registered": len(devices), "existing": False}
    return {"allowed": False, "reason": "device_limit", "registered": len(devices)}


def verify_and_register(key: str) -> dict:
    result = verify(key)
    if not result.get("valid"):
        return result
    payload = result["payload"]
    dev = check_device(payload["id"])
    if not dev.get("allowed"):
        return {"valid": False, "reason": "device_limit", "payload": payload}
    result["device_registered"] = True
    return result
