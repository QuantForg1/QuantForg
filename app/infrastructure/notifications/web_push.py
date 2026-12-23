"""Web Push without third-party libraries (RFC 8291 payload, RFC 8292 VAPID).

Only ``cryptography`` is used. Payloads are encrypted with aes128gcm for the
browser's subscription keys; requests are signed with the server's VAPID
key (ES256 JWT). Nothing here logs keys or payloads.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import struct
import time
from typing import Any
from urllib.parse import urlparse

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

RECORD_SIZE = 4096


def b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def b64u_decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def _hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    return hmac.new(prk, info + b"\x01", hashlib.sha256).digest()[:length]


def _public_bytes(key: ec.EllipticCurvePublicKey) -> bytes:
    return key.public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )


def generate_vapid_keys() -> tuple[str, str]:
    """(private, public) as base64url: raw 32-byte scalar, 65-byte point."""
    key = ec.generate_private_key(ec.SECP256R1())
    priv = key.private_numbers().private_value.to_bytes(32, "big")
    return b64u(priv), b64u(_public_bytes(key.public_key()))


def _private_key(private_b64: str) -> ec.EllipticCurvePrivateKey:
    value = int.from_bytes(b64u_decode(private_b64), "big")
    return ec.derive_private_key(value, ec.SECP256R1())


def encrypt(
    payload: bytes,
    p256dh_b64: str,
    auth_b64: str,
    *,
    salt: bytes | None = None,
    server_key: ec.EllipticCurvePrivateKey | None = None,
) -> bytes:
    """aes128gcm body for one subscription (single record)."""
    ua_public = b64u_decode(p256dh_b64)
    auth_secret = b64u_decode(auth_b64)
    ua_key = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_public)
    as_key = server_key or ec.generate_private_key(ec.SECP256R1())
    as_public = _public_bytes(as_key.public_key())
    shared = as_key.exchange(ec.ECDH(), ua_key)
    prk_key = _hkdf_extract(auth_secret, shared)
    ikm = _hkdf_expand(prk_key, b"WebPush: info\x00" + ua_public + as_public, 32)
    salt = salt or os.urandom(16)
    prk = _hkdf_extract(salt, ikm)
    cek = _hkdf_expand(prk, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = _hkdf_expand(prk, b"Content-Encoding: nonce\x00", 12)
    if len(payload) > RECORD_SIZE - 17 - 86:
        raise ValueError("payload too large for one record")
    ciphertext = AESGCM(cek).encrypt(nonce, payload + b"\x02", None)
    header = salt + struct.pack("!IB", RECORD_SIZE, len(as_public)) + as_public
    return header + ciphertext


def vapid_headers(
    endpoint: str,
    private_b64: str,
    public_b64: str,
    subject: str,
    *,
    ttl_s: int = 43200,
) -> dict[str, str]:
    url = urlparse(endpoint)
    aud = f"{url.scheme}://{url.netloc}"
    header = b64u(json.dumps({"typ": "JWT", "alg": "ES256"}).encode())
    claims = b64u(
        json.dumps(
            {"aud": aud, "exp": int(time.time()) + ttl_s, "sub": subject},
            separators=(",", ":"),
        ).encode()
    )
    signing_input = f"{header}.{claims}".encode()
    der = _private_key(private_b64).sign(signing_input, ec.ECDSA(hashes.SHA256()))
    r, s = decode_dss_signature(der)
    sig = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    jwt = f"{header}.{claims}.{b64u(sig)}"
    return {"Authorization": f"vapid t={jwt}, k={public_b64}"}


def build_request(
    subscription: dict[str, Any],
    message: dict[str, Any],
    *,
    private_b64: str,
    public_b64: str,
    subject: str,
    ttl: int = 86400,
) -> tuple[str, dict[str, str], bytes]:
    endpoint = str(subscription["endpoint"])
    body = encrypt(
        json.dumps(message, separators=(",", ":")).encode(),
        str(subscription["p256dh"]),
        str(subscription["auth"]),
    )
    headers = {
        **vapid_headers(endpoint, private_b64, public_b64, subject),
        "Content-Encoding": "aes128gcm",
        "Content-Type": "application/octet-stream",
        "TTL": str(ttl),
        "Urgency": "normal",
    }
    return endpoint, headers, body
