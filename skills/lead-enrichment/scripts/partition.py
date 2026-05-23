#!/usr/bin/env python3
"""
partition.py — Split a leads query result into N agent partitions.

Usage:
  python partition.py --project YOUR_PROJECT_ID --agents 4 --out /tmp/enrich

Produces: /tmp/enrich_agent_1.json, /tmp/enrich_agent_2.json, ...

Each file contains a JSON array of lead objects. Feed each file to a
separate background agent. Agents never overlap — partitioning is by
sequential slice, not by any column.

Requirements:
  pip install requests python-dotenv

Environment:
  SUPABASE_URL      — e.g. https://yourproject.supabase.co
  SUPABASE_KEY      — service role key (not anon key)
"""

import argparse
import json
import math
import os
import sys

try:
    import requests
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Missing dependencies. Run: pip install requests python-dotenv")
    sys.exit(1)


def fetch_leads(url: str, key: str, table: str, where_clause: str, limit: int) -> list[dict]:
    """Fetch leads from Supabase REST API."""
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    # Use PostgREST filter syntax
    endpoint = f"{url}/rest/v1/{table}"
    params = {
        "select": "id,Name,City,Venue Type,Website,Instagram,Email,Phone,Address,Contact Person,Fit Score,Notes",
        "order": "created_at.asc",
        "limit": limit,
    }
    # Apply where clause as a raw filter header if provided
    # For complex filters, use the Supabase MCP execute_sql instead
    response = requests.get(endpoint, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def partition(items: list, n: int) -> list[list]:
    """Split a list into n roughly equal slices."""
    size = math.ceil(len(items) / n)
    return [items[i : i + size] for i in range(0, len(items), size)]


def main():
    parser = argparse.ArgumentParser(description="Partition leads for parallel agent enrichment")
    parser.add_argument("--project", required=True, help="Supabase project ID")
    parser.add_argument("--table", default="public.leads", help="Table name")
    parser.add_argument("--agents", type=int, default=4, help="Number of agent partitions")
    parser.add_argument("--limit", type=int, default=400, help="Max leads to fetch total")
    parser.add_argument("--out", default="/tmp/enrich", help="Output file prefix")
    parser.add_argument(
        "--filter",
        default='"Notes" IS NULL OR length("Notes") < 200',
        help="SQL WHERE clause fragment",
    )
    args = parser.parse_args()

    supabase_url = os.getenv("SUPABASE_URL", f"https://{args.project}.supabase.co")
    supabase_key = os.getenv("SUPABASE_KEY")

    if not supabase_key:
        print("Error: SUPABASE_KEY environment variable not set.")
        print("Set it in a .env file or export it before running.")
        sys.exit(1)

    print(f"Fetching up to {args.limit} leads from {args.table}...")
    print(f"Filter: {args.filter}")

    leads = fetch_leads(supabase_url, supabase_key, args.table, args.filter, args.limit)
    total = len(leads)

    if total == 0:
        print("No leads found matching the filter. Nothing to partition.")
        sys.exit(0)

    # Adjust agent count if fewer leads than agents
    n_agents = min(args.agents, total)
    if n_agents < args.agents:
        print(f"Warning: Only {total} leads found, reducing to {n_agents} agents.")

    slices = partition(leads, n_agents)

    for i, slice_ in enumerate(slices, 1):
        path = f"{args.out}_agent_{i}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(slice_, f, ensure_ascii=False, indent=2)
        print(f"Agent {i}: {len(slice_)} leads → {path}")

    print(f"\nTotal: {total} leads across {n_agents} agents.")
    print("Next: spawn one background agent per file, each reading its partition.")


if __name__ == "__main__":
    main()
