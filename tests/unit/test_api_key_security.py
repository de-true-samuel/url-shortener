"""Unit tests for API-key generation and SHA-256 / HMAC-SHA256 hashing (T-11, FR-7, NFR-3)."""

import hashlib
import hmac
import string

from url_shortener.core.security import generate_api_key, hash_api_key

_HEX_CHARS = set(string.hexdigits[:16])


def test_generate_api_key_has_sk_prefix_and_high_entropy() -> None:
    """T-11 / FR-7 AC-7.1: Generated keys start with sk_, carry >=256 bits, and never repeat."""
    k1 = generate_api_key()
    k2 = generate_api_key()

    assert k1.startswith("sk_")
    assert k2.startswith("sk_")
    assert k1 != k2
    token_part = k1.removeprefix("sk_")
    # 32 random bytes base64url-encoded without padding is 43 chars.
    assert len(token_part) >= 43


def test_hash_api_key_produces_64_char_hex_sha256_or_hmac() -> None:
    """T-11 / FR-7, NFR-3: Hashing is deterministic 64-char hex and honors API_KEY_PEPPER."""
    raw = "sk_example_token_value_12345"

    unpeppered = hash_api_key(raw)
    assert len(unpeppered) == 64
    assert set(unpeppered) <= _HEX_CHARS
    assert unpeppered != raw
    assert unpeppered == hashlib.sha256(raw.encode("utf-8")).hexdigest()

    peppered = hash_api_key(raw, pepper="super-secret-pepper")
    assert len(peppered) == 64
    assert peppered != unpeppered
    assert (
        peppered
        == hmac.new(b"super-secret-pepper", raw.encode("utf-8"), hashlib.sha256).hexdigest()
    )
