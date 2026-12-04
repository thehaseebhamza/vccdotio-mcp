# Vcc.io MCP & CLI

[![mcptry](https://mcptry.com/badge/io.vcc/mcp)](https://mcptry.com/servers/io.vcc/mcp)

Official remote MCP server documentation, registry manifest (`io.vcc/mcp`), and Python CLI / stdio MCP proxy for [Vcc.io](https://vcc.io) — No-KYC virtual credit cards and smart wallet software.

## Remote MCP (Recommended)

Endpoint: **https://vcc.io/mcp** (`streamable-http`)

Public tools work without any API key or account. Optional `Authorization: Bearer <token>` unlocks authenticated wallet and Card API tools.

### Claude Code

```bash
claude mcp add --transport http vcc-io https://vcc.io/mcp
```

### Cursor / Claude Desktop / Codex

```json
{
  "mcpServers": {
    "vcc-io": {
      "url": "https://vcc.io/mcp"
    }
  }
}
```

## Available Tools

**Public (no key needed):**
- `get_product_facts` — official Vcc.io product facts, No-KYC scope, and disclosures
- `get_pricing` — current public pricing for deposits, cards, top-ups, withdrawals, API, and White Label
- `search_merchants` — search confirmed merchants / where-it-works by merchant name, BIN, currency, or status
- `get_merchant` — detailed BIN acceptance notes for a confirmed merchant
- `list_public_links` — canonical public URLs (pricing, CLI & MCP, extensions, Mini App, docs)

**Authenticated (`Authorization: Bearer <token>`):**
- `list_wallets` — list signed-in user wallet balances
- `list_cards` — list virtual cards (last4, status, balance only — never full PAN or CVV)

**Card Issuing API (`Authorization: Bearer <token>` + `api_access`):**
- `list_card_products` — list issuable card products/BINs
- `issue_card` — issue a virtual card from a product id
- `topup_card` — top up an owned card from a wallet
- `freeze_card` — freeze an owned card
- `unfreeze_card` — unfreeze an owned card
- `list_deposit_methods` — list wallet deposit methods

## Local CLI & Stdio MCP Proxy

Requires Python 3.10+ (stdlib only, no third-party dependencies).

```bash
pipx install git+https://github.com/thehaseebhamza/vccdotio-mcp.git
# or run from a local clone:
python -m vcc --help
```

### Commands

```bash
python -m vcc login
python -m vcc balance
python -m vcc cards
python -m vcc facts
python -m vcc logout
python -m vcc mcp   # stdio MCP proxy to https://vcc.io/mcp
```

### Local Stdio Config

```json
{
  "mcpServers": {
    "vcc-io": {
      "command": "python",
      "args": ["-m", "vcc", "mcp"],
      "env": {
        "VCC_API_BASE": "https://vcc.io"
      }
    }
  }
}
```

## Links

- CLI & MCP docs: https://vcc.io/cli
- Developer / Card Issuing API: https://vcc.io/developers
- Official MCP Registry: https://registry.modelcontextprotocol.io/v0.1/servers/io.vcc%2Fmcp/versions/latest
