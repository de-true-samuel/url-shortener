"""Unit tests for Base62 encoding, reserved words, and retry exhaustion (T-5, FR-1)."""

from unittest.mock import MagicMock

import pytest

from url_shortener.core.errors import AppError
from url_shortener.services.links import create_link
from url_shortener.services.short_code import (
    BASE62_ALPHABET,
    decode_base62,
    encode_base62,
    is_reserved_code,
)


def test_base62_alphabet_order() -> None:
    """T-5 / FR-1: Ordered Base62 alphabet matches SPEC.md AC-1.4."""
    assert BASE62_ALPHABET == "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    assert len(BASE62_ALPHABET) == 62


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "0"),
        (1, "1"),
        (61, "Z"),
        (62, "10"),
        (1_000_000, "4c92"),
        (2**62, "5uFzovh2zo4"),
    ],
)
def test_base62_encode_decode_round_trip(value: int, expected: str) -> None:
    """T-5: Base62 encoding matches expected output and round-trips losslessly."""
    encoded = encode_base62(value)
    assert encoded == expected
    assert decode_base62(encoded) == value


def test_base62_rejects_negative_or_invalid_inputs() -> None:
    """T-5: Negative integers and non-Base62 strings raise ValueError."""
    with pytest.raises(ValueError):
        encode_base62(-1)
    with pytest.raises(ValueError):
        decode_base62("")
    with pytest.raises(ValueError):
        decode_base62("bad-code!")


@pytest.mark.parametrize(
    ("candidate", "expected"),
    [
        ("api", True),
        ("API", True),
        ("health", True),
        ("docs", True),
        ("openapi.json", True),
        ("4c92", False),
        ("my-link", False),
    ],
)
def test_reserved_words_check_is_case_insensitive(candidate: str, expected: bool) -> None:
    """T-5: Reserved path names are blocked case-insensitively."""
    assert is_reserved_code(candidate) is expected


def test_create_link_raises_500_when_retry_loop_exhausted(monkeypatch: pytest.MonkeyPatch) -> None:
    """T-5 / FR-1 AC-1.4: Exhausting 5 code-generation attempts raises 500 INTERNAL_ERROR."""
    fake_db = MagicMock()
    # Always draw an ID whose Base62 code is a reserved word ("docs" -> 531148)
    reserved_id = decode_base62("docs")
    fake_db.execute.return_value.scalar_one.return_value = reserved_id

    with pytest.raises(AppError) as exc_info:
        create_link(
            fake_db,
            target_url="https://example.com/test",
            base_url="http://localhost:8000",
        )

    assert exc_info.value.status_code == 500
    assert exc_info.value.code == "INTERNAL_ERROR"
    assert fake_db.execute.call_count == 5
