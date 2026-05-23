#!/usr/bin/env python3
"""
partition.py — Split a leads list into N agent partitions.

Usage (recommended — query via MCP first, then partition):
  python partition.py --input-file leads.json --agents 4 --out /tmp/enrich

Usage (REST API, IS NULL filters only):
  python partition.py --project YOUR_PROJECT_ID --agents 4 --out /tmp/enrich
  python partition.py --project YOUR_PROJECT_ID --null-column Notes --agents 4 --out /tmp/enrich

The PostgREST REST API cannot filter by computed expressions like length("Notes") < 200.
For complex filters, use the Supabase MCP execute_sql tool to run your query, save the
result as JSON, and pass it via --input-file. Example SQL:

  SELECT id, "Name", "City", "Website", "Instagram", "Email", "Phone",
         "Address", "Contact Person", "Fit Score", "Notes"
  FROM your_table
  WHERE "Notes" IS NULL OR length("Notes") < 200
  ORDER BY created_at ASC
  LIMIT 400;

Produces: /tmp/enrich_agent_1.json, /tmp/enrich_agent_2.json, ...

Each file contains a JSON array of lead objects. Feed one file per background agent.
Agents never overlap — partitioning is by sequential slice, not by any column.

Requirements:
  pip install requests python-dotenv  (not needed for --input-file mode)
"""

import argparse
import json
import math
import os
import sys


def fetch_leads_rest(
    url: str, key: str, table: str, columns: str, null_column: str | None, limit: int
) -> list[dict]:
    """Fetch leads from Supabase REST API. Supports IS NULL column filters only."""
    try:
        import requests
    except ImportError:
        print("Missing dependency. Run: pip install requests")
        sys.exit(1)

    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    endpoint = f"{url}/rest/v1/{table}"
    params: dict = {
        "select": columns,
        "order": "created_at.asc",
        "limit": limit,
    }
    if null_column:
        # PostgREST IS NULL filter syntax
        params[f'"{null_column}"'] = "is.null"

    response = requests.get(endpoint, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def partition(items: list, n: int) -> list[list]:
    """Split a list into n roughly equal sequential slices."""
    size = math.ceil(len(items) / n)
    return [items[i : i + size] for i in range(0, len(items), size)]


def main():
    parser = argparse.ArgumentParser(
        description="Partition leads for parallel agent enrichment",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--input-file",
        help="JSON file of pre-queried leads (bypasses REST API; use for complex filters)",
    )
    input_group.add_argument(
        "--project",
        help="Supabase project ID (REST API mode; IS NULL filters only)",
    )

    parser.add_argument(
        "--table",
        default="leads",
        help="Table name only, no schema prefix (REST API mode). PostgREST serves the public schema by default.",
    )
    parser.add_argument(
        "--null-column",
        help='Filter rows where this column IS NULL (REST API mode), e.g. "Notes"',
    )
    parser.add_argument(
        "--columns",
        default='id,"Name","City","Venue Type","Website","Instagram","Email","Phone","Address","Contact Person","Fit Score","Notes"',
        help="Comma-separated columns to SELECT (REST API mode). Adapt to your schema.",
    )
    parser.add_argument("--agents", type=int, default=4, help="Number of agent partitions")
    parser.add_argument("--limit", type=int, default=400, help="Max leads to fetch (REST API mode)")
    parser.add_argument("--out", default="/tmp/enrich", help="Output file path prefix")
    args = parser.parse_args()

    if args.input_file:
        print(f"Loading leads from {args.input_file}...")
        with open(args.input_file, encoding="utf-8") as f:
            leads = json.load(f)
        if not isinstance(leads, list):
            print(
                f"Error: {args.input_file} must contain a JSON array, got {type(leads).__name__}.\n"
                "If you saved a raw PostgREST response, extract the array first:\n"
                '  python -c "import json,sys; d=json.load(open(sys.argv[1])); json.dump(d[\'data\'] if \'data\' in d else d, open(sys.argv[2],\'w\'))" response.json leads.json'
            )
            sys.exit(1)
        print(f"Loaded {len(leads)} leads.")

    else:  # --project (REST API mode)
        try:
            from dotenv import load_dotenv
            load_dotenv()
        except ImportError:
            pass  # .env loading is optional

        supabase_url = os.getenv("SUPABASE_URL", f"https://{args.project}.supabase.co")
        supabase_key = os.getenv("SUPABASE_KEY")

        if not supabase_key:
            print("Error: SUPABASE_KEY not set.")
            print("Add it to a .env file or: export SUPABASE_KEY=your-service-role-key")
            sys.exit(1)

        if args.null_column:
            print(f'Filter: "{args.null_column}" IS NULL')
        else:
            print("No column filter applied — fetching all rows up to --limit.")
            print("Tip: for length() or other computed filters, use --input-file instead.")

        print(f"Fetching up to {args.limit} leads from {args.table}...")
        leads = fetch_leads_rest(
            supabase_url, supabase_key, args.table, args.columns, args.null_column, args.limit
        )

    total = len(leads)
    if total == 0:
        print("No leads found. Nothing to partition.")
        sys.exit(0)

    n_agents = min(args.agents, total)
    if n_agents < args.agents:
        print(f"Warning: only {total} leads — reducing to {n_agents} agent(s).")

    slices = partition(leads, n_agents)
    for i, slice_ in enumerate(slices, 1):
        path = f"{args.out}_agent_{i}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(slice_, f, ensure_ascii=False, indent=2)
        print(f"Agent {i}: {len(slice_)} leads → {path}")

    print(f"\nTotal: {total} leads across {n_agents} agent(s).")
    print("Next: spawn one background agent per file, each reading its partition.")


if __name__ == "__main__":
    main()
