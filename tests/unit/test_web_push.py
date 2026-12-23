import json
import struct

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.application.services import web_push_service as wp
from app.infrastructure.notifications import web_push as w


def _decrypt(body: bytes, ua_key: ec.EllipticCurvePrivateKey, auth: bytes) -> bytes:
    """Browser-side RFC 8291 decryption, to prove our encryption is right."""
    salt, rs, idlen = body[:16], *struct.unpack("!IB", body[16:21])
    as_public = body[21 : 21 + idlen]
    ct = body[21 + idlen :]
    assert rs == 4096
    ua_public = w._public_bytes(ua_key.public_key())
    shared = ua_key.exchange(
        ec.ECDH(),
        ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), as_public),
    )
    prk_key = w._hkdf_extract(auth, shared)
    ikm = w._hkdf_expand(prk_key, b"WebPush: info\x00" + ua_public + as_public, 32)
    prk = w._hkdf_extract(salt, ikm)
    cek = w._hkdf_expand(prk, b"Content-Encoding: aes128gcm\x00", 16)
    nonce = w._hkdf_expand(prk, b"Content-Encoding: nonce\x00", 12)
    plain = AESGCM(cek).decrypt(nonce, ct, None)
    assert plain.endswith(b"\x02")
    return plain[:-1]


def test_encrypt_roundtrip():
    ua = ec.generate_private_key(ec.SECP256R1())
    auth = b"0123456789abcdef"
    body = w.encrypt(
        b'{"title":"hi"}', w.b64u(w._public_bytes(ua.public_key())), w.b64u(auth)
    )
    assert _decrypt(body, ua, auth) == b'{"title":"hi"}'


def test_vapid_header_is_valid_es256():
    priv, pub = w.generate_vapid_keys()
    h = w.vapid_headers(
        "https://fcm.googleapis.com/fcm/send/abc", priv, pub, "https://x"
    )
    token = h["Authorization"].split("t=")[1].split(",")[0]
    head, claims, sig = token.split(".")
    assert json.loads(w.b64u_decode(claims))["aud"] == "https://fcm.googleapis.com"
    assert len(w.b64u_decode(sig)) == 64
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

    raw = w.b64u_decode(sig)
    der = encode_dss_signature(
        int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")
    )
    pubkey = ec.EllipticCurvePublicKey.from_encoded_point(
        ec.SECP256R1(), w.b64u_decode(pub)
    )
    pubkey.verify(der, f"{head}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))


def test_service_subscribe_send_and_prune_gone():
    wp.reset_for_tests()
    ua = ec.generate_private_key(ec.SECP256R1())
    sub = {
        "endpoint": "https://push.example/abc",
        "keys": {
            "p256dh": w.b64u(w._public_bytes(ua.public_key())),
            "auth": w.b64u(b"a" * 16),
        },
    }
    wp.subscribe("u1", sub)
    assert wp.count_for("u1") == 1
    calls = []

    class R:
        def __init__(self, code):
            self.status_code = code

    def ok(url, headers, content, timeout):
        calls.append((url, headers["Content-Encoding"], len(content)))
        return R(201)

    assert wp.push_to_user("u1", "t", "b", post=ok) == 1
    assert calls[0][1] == "aes128gcm"
    assert wp.push_to_user("u1", "t", "b", post=lambda *_a, **_k: R(410)) == 0
    assert wp.count_for("u1") == 0  # pruned
