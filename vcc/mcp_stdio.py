from __future__ import annotations

import json
import sys
from typing import Any

from .client import VccClient


def _write(message: dict[str, Any] | list[dict[str, Any]]) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def _dispatch_one(client: VccClient, message: Any) -> dict[str, Any] | None:
    if not isinstance(message, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}

    # Notifications: forward, no response required from local side if remote 202s
    if "id" not in message:
        try:
            client.mcp(message)
        except Exception:  # noqa: BLE001
            pass
        return None

    try:
        result = client.mcp(message)
        if result:
            return result
        return {"jsonrpc": "2.0", "id": message.get("id"), "result": {}}
    except Exception as e:  # noqa: BLE001
        return {
            "jsonrpc": "2.0",
            "id": message.get("id"),
            "error": {"code": -32603, "message": str(e)},
        }


def run_stdio(base: str | None = None) -> None:
    """Local stdio MCP that proxies JSON-RPC to https://vcc.io/mcp."""
    client = VccClient(base=base)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            _write({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue

        if isinstance(message, list):
            if not message:
                _write({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}})
                continue
            responses = [res for item in message if (res := _dispatch_one(client, item)) is not None]
            if responses:
                _write(responses)
            continue

        response = _dispatch_one(client, message)
        if response is not None:
            _write(response)
