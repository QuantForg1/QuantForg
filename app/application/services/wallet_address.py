"""Checks that a crypto address is whole and belongs to the chosen network.

A wrong address loses the money for good, so mistyped ones are refused here.
"""

from __future__ import annotations

import hashlib
import re

_B58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_EVM = re.compile(r"^0x[0-9a-fA-F]{40}$")
_BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _base58_version(address: str) -> int | None:
    """Version byte of a Base58Check address, None when the checksum is wrong."""
    number = 0
    for char in address:
        index = _B58.find(char)
        if index < 0:
            return None
        number = number * 58 + index
    try:
        raw = number.to_bytes(25, "big")
    except OverflowError:
        return None
    check = hashlib.sha256(hashlib.sha256(raw[:21]).digest()).digest()[:4]
    return raw[0] if check == raw[21:] else None


def _bech32(address: str, prefix: str) -> bool:
    if address not in (address.lower(), address.upper()):
        return False
    hrp, _, data = address.lower().rpartition("1")
    if hrp != prefix or not 14 <= len(data) <= 74:
        return False
    if any(c not in _BECH32 for c in data):
        return False
    values = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    values += [_BECH32.index(c) for c in data]
    chk = 1
    for value in values:
        top = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ value
        for i, gen in enumerate(
            (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
        ):
            chk ^= gen if (top >> i) & 1 else 0
    # 1 is bech32 (v0), the other constant is bech32m (v1, taproot).
    return chk == (1 if data[0] == "q" else 0x2BC830A3)


def valid_address(network: str, address: str) -> bool:
    if network == "tron":
        return address.startswith("T") and _base58_version(address) == 0x41
    if network == "evm":
        return bool(_EVM.match(address)) and int(address, 16) != 0
    if network == "bitcoin":
        return _base58_version(address) in (0x00, 0x05) or _bech32(address, "bc")
    if network == "solana":
        # A Solana address is a plain 32-byte key, written in base58.
        number = 0
        for char in address:
            index = _B58.find(char)
            if index < 0:
                return False
            number = number * 58 + index
        size = (number.bit_length() + 7) // 8 + len(address) - len(address.lstrip("1"))
        return number != 0 and size == 32
    return False
