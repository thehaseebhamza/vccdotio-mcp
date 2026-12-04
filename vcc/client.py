from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


DEFAULT_BASE = os.environ.get("VCC_API_BASE", "https://vcc.io").rstrip("/")
CONFIG_DIR = Path(os.environ.get("VCC_CONFIG_DIR", Path.home() / ".vcc"))
TOKEN_PATH = CONFIG_DIR / "token.json"


class VccClient:
    def __init__(self, base: str | None = None, token: str | None = None) -> None:
        self.base = (base or DEFAULT_BASE).rstrip("/")
        self.token = token or os.environ.get("VCC_TOKEN") or self._load_token()

    def _load_token(self) -> str | None:
        if not TOKEN_PATH.is_file():
            return None
        try:
            data = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        if not isinstance(data, dict):
            return None
        saved_base = data.get("base")
        if isinstance(saved_base, str) and saved_base.strip():
            if saved_base.strip().rstrip("/") != self.base:
                return None
        token = data.get("token")
        return token if isinstance(token, str) and token else None

    def save_token(self, token: str, user: dict[str, Any] | None = None) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            CONFIG_DIR.chmod(0o700)
        except OSError:
            pass
        payload = {"token": token, "base": self.base, "user": user or {}}
        encoded = json.dumps(payload, indent=2).encode("utf-8")
        tmp_path = CONFIG_DIR / f".token.{os.getpid()}.tmp"
        fd = os.open(str(tmp_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            try:
                tmp_path.chmod(0o600)
            except OSError:
                pass
            os.replace(tmp_path, TOKEN_PATH)
        except BaseException:
            try:
                tmp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        self.token = token

    def clear_token(self) -> None:
        if TOKEN_PATH.is_file():
            TOKEN_PATH.unlink()
        self.token = None

    def request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        *,
        auth: bool = False,
    ) -> dict[str, Any]:
        url = f"{self.base}{path}"
        data = None
        headers = {
            "Accept": "application/json",
            "User-Agent": "vcc-cli/1.0.0",
        }
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if auth:
            if not self.token:
                raise SystemExit("Not logged in. Run: python -m vcc login")
            headers["Authorization"] = f"Bearer {self.token}"

        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(err_body)
            except json.JSONDecodeError:
                parsed = {"message": err_body}
            raise SystemExit(f"HTTP {e.code}: {json.dumps(parsed, indent=2)}") from e
        except urllib.error.URLError as e:
            raise SystemExit(f"Request failed: {e}") from e

        if not raw:
            return {}
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise SystemExit(f"Invalid JSON from {url}") from e

    def login(self, login: str, password: str) -> dict[str, Any]:
        payload = {
            "login": login,
            "password": password,
            "device": {
                "id": "vcc-cli",
                "name": "vcc CLI",
                "platform": "cli",
                "app_version": "1.0.0",
            },
        }
        return self.request("POST", "/api/v1/auth/login", payload)

    def logout(self) -> dict[str, Any]:
        return self.request("POST", "/api/v1/auth/logout", auth=True)

    def wallets(self) -> dict[str, Any]:
        return self.request("GET", "/api/v1/wallets", auth=True)

    def cards(self) -> dict[str, Any]:
        return self.request("GET", "/api/v1/virtual-cards", auth=True)

    def mcp(self, message: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base}/mcp"
        data = json.dumps(message).encode("utf-8")
        headers = {
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "User-Agent": "vcc-cli/1.0.0",
            "MCP-Protocol-Version": "2025-03-26",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        req = urllib.request.Request(url, data=data, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8", errors="replace").strip()
                content_type = (resp.headers.get("Content-Type") or "").lower()
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"MCP HTTP {e.code}: {err_body[:300]}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(f"MCP request failed: {e}") from e
        if not raw:
            return {}
        if "text/event-stream" in content_type or raw.startswith(("event:", "data:")):
            events: list[str] = []
            current_data: list[str] = []
            for ln in raw.splitlines():
                if ln == "":
                    if current_data:
                        events.append("\n".join(current_data))
                        current_data = []
                    continue
                if ln.startswith("data:"):
                    val = ln[5:]
                    if val.startswith(" "):
                        val = val[1:]
                    current_data.append(val)
            if current_data:
                events.append("\n".join(current_data))
            non_empty = [ev.strip() for ev in events if ev.strip()]
            if not non_empty:
                return {}
            raw = non_empty[-1]
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON from {url}") from e

    def facts(self) -> dict[str, Any]:
        return self.mcp({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "get_product_facts", "arguments": {}}})
