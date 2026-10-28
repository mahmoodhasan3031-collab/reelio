import json
import base64
import hashlib
import os
import sys
import csv
import getpass
import argparse
from datetime import date, timedelta
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PrivateFormat,
    PublicFormat,
    BestAvailableEncryption,
    load_pem_private_key,
)

PREFIX = "REELIO1"
DEFAULT_KEY_DIR = Path.home() / ".reelio_keys"
PRIVATE_KEY_PATH = DEFAULT_KEY_DIR / "private.pem"
PUBLIC_KEY_PATH = DEFAULT_KEY_DIR / "public.pem"
LEDGER_PATH = DEFAULT_KEY_DIR / "ledger.csv"
SERIAL_PATH = DEFAULT_KEY_DIR / "serial.txt"


def _b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def cmd_init(args):
    if PRIVATE_KEY_PATH.exists():
        print(f"Keypair already exists at {PRIVATE_KEY_PATH}")
        return
    DEFAULT_KEY_DIR.mkdir(parents=True, exist_ok=True)
    private_key = Ed25519PrivateKey.generate()
    passphrase = getpass.getpass("Passphrase for private key: ")
    repeat = getpass.getpass("Repeat passphrase: ")
    if passphrase != repeat:
        print("Passphrases do not match — aborting.")
        return
    PRIVATE_KEY_PATH.write_bytes(
        private_key.private_bytes(
            encoding=Encoding.PEM,
            format=PrivateFormat.PKCS8,
            encryption_algorithm=BestAvailableEncryption(passphrase.encode()),
        )
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=Encoding.PEM,
        format=PublicFormat.SubjectPublicKeyInfo,
    )
    PUBLIC_KEY_PATH.write_bytes(public_pem)
    print(f"\nKeypair created:")
    print(f"  private key: {PRIVATE_KEY_PATH}  (encrypted — keep offline)")
    print(f"  public key:  {PUBLIC_KEY_PATH}")
    print("\nPublic key to embed in core/license.py (PUBLIC_KEY_PEM):")
    print(public_pem.decode())
    print(
        f"WARNING: copy {DEFAULT_KEY_DIR} to two offline USB drives. "
        "If private.pem is lost, no new licence keys can be signed."
    )


def cmd_key(args):
    if not PRIVATE_KEY_PATH.exists():
        print(f"No keypair at {PRIVATE_KEY_PATH} — run: python tools/keygen.py init")
        return
    passphrase = getpass.getpass("Private key passphrase: ")
    private_key = load_pem_private_key(
        PRIVATE_KEY_PATH.read_bytes(), password=passphrase.encode()
    )

    serial = 1
    if SERIAL_PATH.exists():
        try:
            serial = int(SERIAL_PATH.read_text().strip()) + 1
        except ValueError:
            serial = 1
    SERIAL_PATH.write_text(str(serial))

    today = date.today()
    year = today.year
    lic_id = f"REELIO-{year}-{serial:04d}"
    expires = date(today.year + args.years, today.month, today.day)
    payload = {
        "v": 1,
        "id": lic_id,
        "name": args.name,
        "email_hash": hashlib.sha256(args.email.lower().encode()).hexdigest()[:16],
        "issued": today.isoformat(),
        "expires": expires.isoformat(),
        "tier": args.tier,
        "devices": args.devices,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode()
    signature = private_key.sign(payload_bytes)
    key = f"{PREFIX}.{_b64url(payload_bytes)}.{_b64url(signature)}"

    new_ledger = not LEDGER_PATH.exists()
    with open(LEDGER_PATH, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_ledger:
            writer.writerow(
                ["lic_id", "issued", "expires", "name", "email", "tier", "devices", "notes"]
            )
        writer.writerow(
            [lic_id, today.isoformat(), expires.isoformat(), args.name, args.email,
             args.tier, args.devices, args.notes]
        )

    print("\nLicence key:")
    print(key)
    print("\nPayload:")
    print(json.dumps(payload, indent=2))
    print(f"\nRecorded in {LEDGER_PATH}")


def cmd_verify(args):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    import core.license as lic

    result = lic.verify(args.key)
    print(json.dumps(result, indent=2))


def main():
    parser = argparse.ArgumentParser(description="Reelio vendor licence keygen")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="generate the vendor Ed25519 keypair")
    p_init.set_defaults(func=cmd_init)

    p_key = sub.add_parser("key", help="sign a licence key for a customer")
    p_key.add_argument("--name", required=True)
    p_key.add_argument("--email", required=True)
    p_key.add_argument("--tier", default="pro")
    p_key.add_argument("--years", type=int, default=1)
    p_key.add_argument("--devices", type=int, default=3)
    p_key.add_argument("--notes", default="")
    p_key.set_defaults(func=cmd_key)

    p_verify = sub.add_parser("verify", help="verify a licence key offline (debug)")
    p_verify.add_argument("key", help="the REELIO1.<payload>.<signature> key string")
    p_verify.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
