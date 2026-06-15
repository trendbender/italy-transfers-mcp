# Italy Transfers MCP Server

Real-time transport prices between Italian cities for AI assistants.

**Endpoint:** `https://italyfare.com/mcp`
**Protocol:** MCP Streamable HTTP (2025-03-26)

## What it does

Search trains, buses, ferries and private transfers across 71+ routes in Italy. Prices updated daily from official providers.

## Tools

**search_italy_transport** — Search transport options between two cities
- `from_city`: city slug (rome, milan, florence, venice, naples, bologna, turin, genoa...)
- `to_city`: destination city slug
- `date`: optional YYYY-MM-DD

**list_italy_routes** — List all 71+ available routes with cheapest prices

**get_route_info** — Detailed price ranges and travel times for a route

**get_cheapest_travel_day** — Find the cheapest day of the week to travel

## Usage in Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "italy-transfers": {
      "type": "http",
      "url": "https://italyfare.com/mcp"
    }
  }
}
```

## Usage in Cursor / VS Code

```json
{
  "mcp": {
    "servers": {
      "italy-transfers": {
        "type": "http",
        "url": "https://italyfare.com/mcp"
      }
    }
  }
}
```

## Local Installation

```bash
pip install mcp httpx
python3 server.py --transport stdio
```

## Example Queries

- "What is the cheapest way to get from Rome to Florence?"
- "Find trains from Milan to Venice on 2026-07-15"
- "What day is cheapest to travel from Naples to Rome?"
- "List all routes from Milan"

## Data Coverage

- 71 routes across 20+ Italian cities
- Train (Trenitalia, Italo), Bus (FlixBus, Itabus), Ferry, Private Transfer
- Prices in EUR, updated daily
- Airports: FCO (Fiumicino), CIA (Ciampino), MXP (Malpensa), LIN (Linate), NAP, VCE (Marco Polo)
