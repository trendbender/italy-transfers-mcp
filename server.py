#!/usr/bin/env python3
"""
Italy Transfers MCP Server
Provides AI assistants with real-time train, bus, and transfer prices between Italian cities.

Usage:
  stdio (default):          python3 server.py
  HTTP/SSE (public server): python3 server.py --transport streamable-http --port 8766
"""

import argparse
import os
import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.server import TransportSecuritySettings

API_BASE = "https://italyfare.com"
INTERNAL_API = os.environ.get("ITALYFARE_API", "http://localhost:8765")

_transport = os.environ.get("MCP_TRANSPORT", "stdio")
_host = os.environ.get("MCP_HOST", "127.0.0.1")
_port = int(os.environ.get("MCP_PORT", "8766"))

mcp = FastMCP(
    "Italy Transfers",
    instructions=(
        "Use this server to find transport options between Italian cities. "
        "You can search for trains, buses, ferries and transfers with live prices. "
        "All prices are in EUR and updated daily from official providers."
    ),
    host=_host,
    port=_port,
    transport_security=TransportSecuritySettings(
        allowed_hosts=["italyfare.com", "www.italyfare.com", "127.0.0.1", "localhost"],
        allowed_origins=["https://italyfare.com", "https://www.italyfare.com"],
    ),
)


@mcp.tool()
async def search_italy_transport(
    from_city: str,
    to_city: str,
    date: str = "",
) -> str:
    """
    Search for transport options between two Italian cities.

    Args:
        from_city: Origin city slug (e.g. 'rome', 'milan', 'florence', 'venice', 'naples', 'bologna')
        to_city: Destination city slug (e.g. 'rome', 'milan', 'florence', 'venice', 'naples', 'bologna')
        date: Optional travel date in YYYY-MM-DD format

    Returns:
        JSON with transport options, prices, and operators
    """
    params = {"from": from_city.lower(), "to": to_city.lower()}
    if date:
        params["date"] = date

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(f"{INTERNAL_API}/api/v1/search", params=params)
            if resp.status_code == 404:
                return f"No routes found from {from_city} to {to_city}."
            if not resp.is_success:
                return f"API error: {resp.status_code}"

            data = resp.json()
            results = data.get("results", [])
            if not results:
                return f"No transport options found from {from_city} to {to_city}."

            lines = [
                f"Transport from {data['route']['from_name']} to {data['route']['to_name']}:",
                f"Total suppliers: {data.get('total_suppliers', 0)}",
                "",
            ]
            for group in results:
                t = group["transport_type"]
                cheapest = group["cheapest_eur"]
                lines.append(f"[{t.upper()}] from €{cheapest:.2f}")
                for sup in group.get("suppliers", [])[:3]:
                    label = sup["supplier"].replace("_", " ").title()
                    offers = sup.get("offers", [])
                    if offers:
                        min_p = min(o["price_eur"] for o in offers)
                        lines.append(f"  • {label}: from €{min_p:.2f} ({len(offers)} options)")

            return "\n".join(lines)

        except httpx.RequestError as e:
            return f"Network error: {e}"


@mcp.tool()
async def list_italy_routes() -> str:
    """
    List all available transport routes between Italian cities.

    Returns:
        JSON list of routes with cheapest prices and number of offers
    """
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(f"{INTERNAL_API}/api/v1/routes")
            if not resp.is_success:
                return f"API error: {resp.status_code}"

            routes = resp.json()
            lines = [f"Available routes ({len(routes)} total):", ""]
            for r in sorted(routes, key=lambda x: x.get("offers_count", 0), reverse=True)[:30]:
                from_n = r.get("from_name", r.get("from", ""))
                to_n = r.get("to_name", r.get("to", ""))
                cheapest = r.get("cheapest_eur")
                count = r.get("offers_count", 0)
                price_str = f" — from €{cheapest:.0f}" if cheapest else ""
                lines.append(f"• {from_n} → {to_n}{price_str} ({count} offers)")

            return "\n".join(lines)

        except httpx.RequestError as e:
            return f"Network error: {e}"


@mcp.tool()
async def get_cheapest_travel_day(from_city: str, to_city: str) -> str:
    """
    Find the cheapest day of the week to travel between two Italian cities.

    Args:
        from_city: Origin city slug (e.g. 'rome', 'milan', 'florence')
        to_city: Destination city slug (e.g. 'rome', 'milan', 'florence')

    Returns:
        Day-by-day price breakdown showing the cheapest day to travel
    """
    params = {"from": from_city.lower(), "to": to_city.lower()}

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(f"{INTERNAL_API}/api/v1/calendar", params=params)
            if resp.status_code == 404:
                return f"No price calendar data for {from_city} → {to_city}. Try a major city-pair route."
            if not resp.is_success:
                return f"API error: {resp.status_code}"

            data = resp.json()
            cheapest_day = data.get("cheapest_day", "N/A")
            cheapest_eur = data.get("cheapest_eur", 0)

            lines = [
                f"Best day to travel: {data['route']['from_name']} → {data['route']['to_name']}",
                f"Cheapest day: {cheapest_day} (from €{cheapest_eur:.2f})",
                "",
                "Price by day:",
            ]
            for d in data.get("days", []):
                marker = " ← CHEAPEST" if d["is_cheapest"] else ""
                lines.append(
                    f"  {d['day']:10s}  cheapest €{d['cheapest_eur']:.2f}  avg €{d['avg_price_eur']:.2f}{marker}"
                )

            return "\n".join(lines)

        except httpx.RequestError as e:
            return f"Network error: {e}"


@mcp.tool()
async def get_route_info(from_city: str, to_city: str) -> str:
    """
    Get detailed information about a transport route between two Italian cities,
    including available transport modes, price ranges, and travel times.

    Args:
        from_city: Origin city slug (e.g. 'rome', 'milan', 'florence', 'venice', 'naples')
        to_city: Destination city slug

    Returns:
        Detailed route information
    """
    params = {"from": from_city.lower(), "to": to_city.lower()}

    async with httpx.AsyncClient(timeout=15) as client:
        try:
            resp = await client.get(f"{INTERNAL_API}/api/v1/search", params=params)
            if resp.status_code == 404:
                return f"Route not found: {from_city} → {to_city}"
            if not resp.is_success:
                return f"API error: {resp.status_code}"

            data = resp.json()
            results = data.get("results", [])
            from_n = data["route"]["from_name"]
            to_n = data["route"]["to_name"]

            if not results:
                return f"No transport data available for {from_n} → {to_n}."

            lines = [f"Route: {from_n} → {to_n}", f"Book at: {API_BASE}/{from_city}-to-{to_city}", ""]

            for group in results:
                t = group["transport_type"]
                cheapest = group["cheapest_eur"]
                suppliers = group.get("suppliers", [])
                lines.append(f"{t.upper()} — from €{cheapest:.2f}")
                for sup in suppliers:
                    offers = sup.get("offers", [])
                    if not offers:
                        continue
                    prices = [o["price_eur"] for o in offers if o["price_eur"] > 0]
                    durations = [
                        o["duration_minutes"]
                        for o in offers
                        if o.get("duration_minutes") and o["duration_minutes"] > 0
                    ]
                    label = sup["supplier"].replace("_", " ").title()
                    price_str = f"€{min(prices):.2f}–€{max(prices):.2f}" if prices else "N/A"
                    dur_str = f"{min(durations)}–{max(durations)} min" if durations else ""
                    parts = [f"  • {label}: {price_str}"]
                    if dur_str:
                        parts.append(dur_str)
                    lines.append("  ".join(parts))
                lines.append("")

            return "\n".join(lines).rstrip()

        except httpx.RequestError as e:
            return f"Network error: {e}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Italy Transfers MCP Server")
    parser.add_argument(
        "--transport",
        default=_transport,
        choices=["stdio", "sse", "streamable-http"],
        help="Transport protocol (default: stdio)",
    )
    parser.add_argument("--host", default=_host)
    parser.add_argument("--port", type=int, default=_port)
    args = parser.parse_args()

    # Re-create with correct host/port if overridden via CLI
    if args.host != _host or args.port != _port:
        mcp.settings.host = args.host
        mcp.settings.port = args.port

    mcp.run(transport=args.transport)
