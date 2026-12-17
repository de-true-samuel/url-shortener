"""Base62 short-code encoding/decoding and reserved-word checks (T-5, FR-1)."""

BASE62_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_BASE = len(BASE62_ALPHABET)
_CHAR_TO_VAL = {char: idx for idx, char in enumerate(BASE62_ALPHABET)}

RESERVED_WORDS: frozenset[str] = frozenset(
    {
        "api",
        "docs",
        "redoc",
        "openapi.json",
        "health",
        "static",
        "favicon.ico",
        "robots.txt",
        "admin",
        "metrics",
    }
)


def encode_base62(num: int) -> str:
    """Encode a non-negative integer into a Base62 string."""
    if num < 0:
        raise ValueError("num must be non-negative")
    if num == 0:
        return BASE62_ALPHABET[0]

    chars: list[str] = []
    remaining = num
    while remaining > 0:
        remaining, remainder = divmod(remaining, _BASE)
        chars.append(BASE62_ALPHABET[remainder])
    return "".join(reversed(chars))


def decode_base62(code: str) -> int:
    """Decode a Base62 string back into its non-negative integer."""
    if not code:
        raise ValueError("code must not be empty")

    value = 0
    for char in code:
        digit = _CHAR_TO_VAL.get(char)
        if digit is None:
            raise ValueError(f"Invalid Base62 character: {char!r}")
        value = value * _BASE + digit
    return value


def is_reserved_code(code: str) -> bool:
    """Return True if code collides case-insensitively with a reserved route word."""
    return code.lower() in RESERVED_WORDS
