from __future__ import annotations

import argparse
import getpass
import json
import sys

from . import __version__
from .client import VccClient
from .mcp_stdio import run_stdio


def _print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _unwrap(data: dict) -> object:
    # Mobile API envelope: { success, data, ... }
    if isinstance(data, dict) and "data" in data:
        return data["data"]
    return data


def cmd_login(args: argparse.Namespace) -> int:
    client = VccClient(base=args.base)
    login = args.login or input("Email / username / phone: ").strip()
    password = args.password or getpass.getpass("Password: ")
    result = client.login(login, password)
    data = _unwrap(result)
    if not isinstance(data, dict) or not data.get("token"):
        _print_json(result)
        return 1
    client.save_token(str(data["token"]), data.get("user") if isinstance(data.get("user"), dict) else None)
    print(f"Logged in. Token saved. User: {json.dumps(data.get('user'), ensure_ascii=False)}")
    return 0


def cmd_logout(args: argparse.Namespace) -> int:
    client = VccClient(base=args.base)
    if client.token:
        try:
            client.logout()
        except (SystemExit, Exception):  # noqa: BLE001
            pass
    client.clear_token()
    print("Logged out.")
    return 0


def cmd_balance(args: argparse.Namespace) -> int:
    client = VccClient(base=args.base)
    _print_json(_unwrap(client.wallets()))
    return 0


def cmd_cards(args: argparse.Namespace) -> int:
    client = VccClient(base=args.base)
    _print_json(_unwrap(client.cards()))
    return 0


def cmd_facts(args: argparse.Namespace) -> int:
    client = VccClient(base=args.base)
    try:
        result = client.facts()
    except RuntimeError as e:
        raise SystemExit(str(e)) from e
    has_error = isinstance(result, dict) and (
        "error" in result
        or (isinstance(result.get("result"), dict) and bool(result["result"].get("isError")))
    )
    # Prefer structured tool payload when present
    try:
        text = result["result"]["content"][0]["text"]
        _print_json(json.loads(text))
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        _print_json(result)
    return 1 if has_error else 0


def cmd_mcp(args: argparse.Namespace) -> int:
    run_stdio(base=args.base)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vcc", description="vcc.io CLI and MCP proxy")
    p.add_argument("--base", default=None, help="API base URL (default https://vcc.io)")
    p.add_argument("--version", action="version", version=f"vcc {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    login = sub.add_parser("login", help="Sign in and store a Sanctum token")
    login.add_argument("--login", help="Email, username, or phone")
    login.add_argument("--password", help="Password (prefer prompt)")
    login.set_defaults(func=cmd_login)

    logout = sub.add_parser("logout", help="Remove stored token")
    logout.set_defaults(func=cmd_logout)

    balance = sub.add_parser("balance", help="List wallet balances")
    balance.set_defaults(func=cmd_balance)

    cards = sub.add_parser("cards", help="List virtual cards (last4 only)")
    cards.set_defaults(func=cmd_cards)

    facts = sub.add_parser("facts", help="Official product facts via MCP")
    facts.set_defaults(func=cmd_facts)

    mcp = sub.add_parser("mcp", help="Run stdio MCP server (proxies to /mcp)")
    mcp.set_defaults(func=cmd_mcp)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
