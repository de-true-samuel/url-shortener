"""Operator CLI for provisioning and revoking API keys (T-11, FR-7)."""

import argparse
import sys

from url_shortener.core.config import Settings
from url_shortener.db.session import create_db_engine, create_session_factory
from url_shortener.services.auth import (
    AmbiguousApiKeyError,
    ApiKeyNotFoundError,
    create_api_key,
    revoke_api_key,
)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m url_shortener.cli",
        description="Operator CLI for URL Shortener API-key management.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_parser = subparsers.add_parser("create-key", help="Create a new API key.")
    create_parser.add_argument("--name", required=True, help="Human-readable label for the key.")

    revoke_parser = subparsers.add_parser("revoke-key", help="Revoke an existing API key.")
    target_group = revoke_parser.add_mutually_exclusive_group(required=True)
    target_group.add_argument("--id", type=int, dest="key_id", help="Numeric API key ID.")
    target_group.add_argument("--name", help="API key name (fails if ambiguous).")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute operator CLI commands and return process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    settings = Settings()
    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    try:
        with session_factory() as db:
            if args.command == "create-key":
                try:
                    api_key, raw_key = create_api_key(
                        db,
                        name=args.name,
                        pepper=settings.api_key_pepper,
                    )
                except ValueError as exc:
                    print(f"Error: {exc}", file=sys.stderr)
                    return 1
                print(f"Created API key id={api_key.id} name={api_key.name!r}")
                print(f"API Key (shown once, store securely): {raw_key}")
                return 0

            if args.command == "revoke-key":
                try:
                    revoked = revoke_api_key(db, key_id=args.key_id, name=args.name)
                except (AmbiguousApiKeyError, ApiKeyNotFoundError, ValueError) as exc:
                    print(f"Error: {exc}", file=sys.stderr)
                    return 1
                print(
                    f"Revoked API key id={revoked.id} name={revoked.name!r} at={revoked.revoked_at}"
                )
                return 0
    finally:
        engine.dispose()

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
