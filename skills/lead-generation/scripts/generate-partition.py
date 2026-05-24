#!/usr/bin/env python3
"""
generate-partition.py — Split a city/query job list into N agent partitions.

Each agent gets a slice of the city list to generate leads for independently.
Always partition by city — never run two agents on the same city simultaneously
(they can race past dedup and insert duplicates).

Usage:
  python generate-partition.py --cities-file cities.json --agents 3 --out /tmp/generate

cities.json format (JSON array):
  [
    {"city": "Berlin",  "category": "specialty-cafe", "limit": 50},
    {"city": "Hamburg", "category": "specialty-cafe", "limit": 30},
    {"city": "Munich",  "category": "specialty-cafe", "limit": 30}
  ]

Or a simple string array (uses defaults for category and limit):
  ["Berlin", "Hamburg", "Munich", "Vienna", "Zurich"]

Produces: /tmp/generate_agent_1.json, /tmp/generate_agent_2.json, ...

Each file contains a JSON array of job objects. Feed one file per background agent.
Agents receive non-overlapping city slices.

Requirements: none (stdlib only)
"""

import argparse
import json
import math
import sys


DEFAULT_CATEGORY = "all"
DEFAULT_LIMIT = 30


def normalize_jobs(raw: list) -> list[dict]:
    """Normalize the input: accept both string lists and job-object lists."""
    jobs = []
    for item in raw:
        if isinstance(item, str):
            jobs.append({"city": item, "category": DEFAULT_CATEGORY, "limit": DEFAULT_LIMIT})
        elif isinstance(item, dict):
            jobs.append({
                "city": item.get("city", ""),
                "category": item.get("category", DEFAULT_CATEGORY),
                "limit": item.get("limit", DEFAULT_LIMIT),
            })
        else:
            print(f"Warning: skipping unrecognised item: {item!r}", file=sys.stderr)
    return jobs


def partition(items: list, n: int) -> list[list]:
    """Split a list into n roughly equal sequential slices."""
    size = math.ceil(len(items) / n)
    return [items[i : i + size] for i in range(0, len(items), size)]


def main():
    parser = argparse.ArgumentParser(
        description="Partition a city/query job list for parallel /generate agents",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--cities-file",
        required=True,
        help="JSON file containing a list of cities (strings) or job objects",
    )
    parser.add_argument(
        "--agents",
        type=int,
        default=3,
        help="Number of agent partitions to create (default: 3)",
    )
    parser.add_argument(
        "--out",
        default="/tmp/generate",
        help="Output file path prefix (default: /tmp/generate → /tmp/generate_agent_1.json ...)",
    )
    parser.add_argument(
        "--category",
        default=None,
        help="Override category for all jobs (e.g. specialty-cafe)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Override limit for all jobs",
    )
    args = parser.parse_args()

    print(f"Loading jobs from {args.cities_file}...")
    with open(args.cities_file, encoding="utf-8") as f:
        raw = json.load(f)

    if not isinstance(raw, list):
        print(f"Error: {args.cities_file} must contain a JSON array.", file=sys.stderr)
        sys.exit(1)

    jobs = normalize_jobs(raw)

    if args.category:
        for j in jobs:
            j["category"] = args.category
    if args.limit:
        for j in jobs:
            j["limit"] = args.limit

    if not jobs:
        print("No jobs found. Nothing to partition.")
        sys.exit(0)

    print(f"Loaded {len(jobs)} city jobs.")

    n_agents = min(args.agents, len(jobs))
    if n_agents < args.agents:
        print(f"Warning: only {len(jobs)} cities — reducing to {n_agents} agent(s).")

    slices = partition(jobs, n_agents)
    for i, slice_ in enumerate(slices, 1):
        path = f"{args.out}_agent_{i}.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(slice_, f, ensure_ascii=False, indent=2)
        cities = [j["city"] for j in slice_]
        print(f"Agent {i}: {len(slice_)} cities ({', '.join(cities)}) → {path}")

    print(f"\nTotal: {len(jobs)} cities across {n_agents} agent(s).")
    print("Next: spawn one background agent per file.")
    print("Each agent runs /generate for each city in its partition.")
    print("IMPORTANT: never run two agents on the same city simultaneously.")


if __name__ == "__main__":
    main()
