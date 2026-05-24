#!/usr/bin/env python3
"""
export-generated.py — Export newly-generated, unenriched leads to JSON.

Queries your Supabase table for leads that were written by /generate
(have a "Source" value) but not yet enriched (Notes IS NULL or < 200 chars).
Outputs a JSON array compatible with the enrichment skill's partition.py --input-file.

Usage:
  python export-generated.py --project YOUR_PROJECT_ID --out /tmp/generated-leads.json

  # Then pipe to the enrichment partitioner:
  python ../lead-enrichment/scripts/partition.py \\
    --input-file /tmp/generated-leads.json \\
    --agents 4 --out /tmp/enrich

Options:
  --project  Supabase project ID (used to construct the REST API URL)
  --since    Only export leads created on or after this ISO date (e.g. 2026-05-24)
  --city     Filter to one city (ILIKE '%<city>%')
  --out      Output JSON file path (default: /tmp/generated-leads.json)

Requirements:
  pip install requests python-dotenv
"""

import argparse
import json
import os
import sys


def fetch_leads(url: str, key: str, table: str, since: str | None, city: str | None) -> list[dict]:
    try:
        import requests
    except ImportError:
        print("Missing dependency. Run: pip install requests")
        sys.exit(1)

    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "count=none",
    }

    # Build filter params
    params: dict = {
        "select": 'id,"Name","City","Venue Type","Website","Instagram","Email","Phone","Address","Contact Person","Fit Score","Notes","Source"',
        "order": "created_at.asc",
        "limit": 2000,
        # Filter: Source IS NOT NULL AND (Notes IS NULL)
        # Note: length() computed filter requires MCP execute_sql for full accuracy.
        # This REST query gets Notes IS NULL leads only.
        '"Source"': "not.is.null",
        '"Notes"': "is.null",
    }

    if since:
        params["created_at"] = f"gte.{since}"
    if city:
        params['"City"'] = f"ilike.*{city}*"

    endpoint = f"{url}/rest/v1/{table}"
    response = requests.get(endpoint, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(
        description="Export newly-generated unenriched leads for enrichment pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--project",
        required=True,
        help="Supabase project ID (e.g. eowaulttcdbmcomuxbti)",
    )
    parser.add_argument(
        "--table",
        default="leads",
        help="Table name, no schema prefix (default: leads)",
    )
    parser.add_argument(
        "--since",
        default=None,
        help="Only export leads created on or after this ISO date (e.g. 2026-05-24)",
    )
    parser.add_argument(
        "--city",
        default=None,
        help="Filter to one city (case-insensitive substring match)",
    )
    parser.add_argument(
        "--out",
        default="/tmp/generated-leads.json",
        help="Output JSON file path (default: /tmp/generated-leads.json)",
    )
    args = parser.parse_args()

    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    supabase_url = os.getenv("SUPABASE_URL", f"https://{args.project}.supabase.co")
    supabase_key = os.getenv("SUPABASE_KEY")

    if not supabase_key:
        print("Error: SUPABASE_KEY not set.")
        print("Add it to a .env file or: export SUPABASE_KEY=your-service-role-key")
        sys.exit(1)

    filters = []
    if args.since:
        filters.append(f"created_at >= {args.since}")
    if args.city:
        filters.append(f"City ILIKE '%{args.city}%'")
    filter_desc = " AND ".join(filters) if filters else "none"
    print(f"Fetching unenriched generated leads (Source IS NOT NULL, Notes IS NULL)...")
    print(f"Filters: {filter_desc}")

    leads = fetch_leads(supabase_url, supabase_key, args.table, args.since, args.city)

    if not leads:
        print("No unenriched generated leads found.")
        sys.exit(0)

    print(f"Found {len(leads)} leads.")

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(leads, f, ensure_ascii=False, indent=2)

    print(f"Saved to {args.out}")
    print()
    print("Next: partition for parallel enrichment:")
    print(f"  python ../lead-enrichment/scripts/partition.py \\")
    print(f"    --input-file {args.out} \\")
    print(f"    --agents 4 --out /tmp/enrich")


if __name__ == "__main__":
    main()
