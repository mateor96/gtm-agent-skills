"""
generate-tiles.py — populate tile_coverage for a city.

Creates a degree-grid of tiles covering the city bounding box and inserts
all tiles as 'pending' into the tile_coverage table.

City bounds are resolved automatically via Nominatim. Tile size is chosen
automatically based on OSM café density — denser cities get smaller tiles
to avoid Overpass timeouts during generation runs.

Run once per city before using /generate --tile:
  python scripts/generate-tiles.py --city Berlin --country DE
  python scripts/generate-tiles.py --city Potsdam --country DE
  python scripts/generate-tiles.py --city Amsterdam --country NL
  python scripts/generate-tiles.py --city Berlin --country DE --tile-size 0.02

To replace existing tiles for a city (e.g. when changing tile size):
  python scripts/generate-tiles.py --city Berlin --country DE --replace

Requirements:
  pip install requests
  SUPABASE_KEY env var set (service role key from Supabase Dashboard > Settings > API)
"""

import argparse
import math
import os
import sys
import time
import requests

# Tile size thresholds based on estimated avg nodes per 0.05° tile
TILE_SIZE_AUTO_THRESHOLDS = [
    (50, 0.02),   # avg > 50 nodes/tile → very dense → 0.02° (~2 km)
    (20, 0.03),   # avg > 20 nodes/tile → dense     → 0.03° (~3 km)
    (0,  0.05),   # default                          → 0.05° (~5 km)
]
MAX_TILES        = 2000
SUPABASE_PROJECT = os.environ.get("SUPABASE_PROJECT_ID", "")
NOMINATIM_URL    = "https://nominatim.openstreetmap.org/search"
NOMINATIM_UA     = "generate-tiles/1.0 (lead-generation-skill)"
OVERPASS_PRIMARY = "https://overpass-api.de/api/interpreter"
OVERPASS_MIRROR  = "https://overpass.kumi.systems/api/interpreter"


def lookup_bbox(city: str, country: str | None) -> tuple:
    """Query Nominatim for a city's bounding box. Returns (south, west, north, east, display_name)."""
    params = {
        "q":              city,
        "format":         "jsonv2",
        "limit":          5,
        "addressdetails": 1,
    }
    if country:
        params["countrycodes"] = country.lower()

    resp = requests.get(NOMINATIM_URL, params=params,
                        headers={"User-Agent": NOMINATIM_UA}, timeout=10)
    resp.raise_for_status()
    results = resp.json()

    if not results:
        hint = f" in country '{country}'" if country else ""
        raise ValueError(
            f"Nominatim returned no results for '{city}'{hint}. "
            "Try --country=XX to disambiguate (e.g. --country=DE)."
        )

    best = next((r for r in results if 10 <= r.get("place_rank", 99) <= 16), results[0])
    bb = best["boundingbox"]  # [min_lat, max_lat, min_lon, max_lon]
    south, north, west, east = float(bb[0]), float(bb[1]), float(bb[2]), float(bb[3])
    return south, west, north, east, best.get("display_name", city)


def count_osm_cafes(bbox: tuple) -> int | None:
    """
    Run a lightweight Overpass count query to estimate café density.
    Returns total node count, or None if the query fails.
    """
    south, west, north, east = bbox
    query = (
        f"[out:json][timeout:15];"
        f'node["amenity"="cafe"]({south},{west},{north},{east});'
        f"out count;"
    )
    for url in (OVERPASS_PRIMARY, OVERPASS_MIRROR):
        try:
            resp = requests.get(url, params={"data": query}, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                elements = data.get("elements", [])
                if elements and elements[0].get("type") == "count":
                    return int(elements[0]["tags"].get("nodes", 0))
            time.sleep(2)
        except Exception:
            time.sleep(2)
            continue
    return None


def pick_tile_size(total_cafes: int, bbox: tuple) -> tuple[float, str]:
    """
    Choose tile size based on average nodes per 0.05° tile.
    Returns (tile_size, reason_string).
    """
    south, west, north, east = bbox
    num_tiles_at_default = (
        math.ceil((north - south) / 0.05) * math.ceil((east - west) / 0.05)
    )
    avg_per_tile = total_cafes / max(num_tiles_at_default, 1)

    for threshold, size in TILE_SIZE_AUTO_THRESHOLDS:
        if avg_per_tile > threshold:
            return size, f"{total_cafes} cafés total, ~{avg_per_tile:.0f} avg per 0.05° tile"

    return 0.05, f"{total_cafes} cafés total, ~{avg_per_tile:.0f} avg per 0.05° tile"


def generate_tiles(city: str, bbox: tuple, tile_size: float) -> list[dict]:
    south, west, north, east = bbox
    tiles = []
    lat = south
    while lat < north:
        lon = west
        while lon < east:
            tiles.append({
                "id":         f"{lat:.2f}_{lon:.2f}",
                "city":       city,
                "bbox_south": round(lat, 6),
                "bbox_west":  round(lon, 6),
                "bbox_north": round(min(lat + tile_size, north), 6),
                "bbox_east":  round(min(lon + tile_size, east), 6),
                "status":     "pending",
            })
            lon = round(lon + tile_size, 6)
        lat = round(lat + tile_size, 6)
    return tiles


def delete_existing_tiles(city: str, project: str, api_key: str) -> int:
    url = f"https://{project}.supabase.co/rest/v1/tile_coverage"
    headers = {
        "apikey":        api_key,
        "Authorization": f"Bearer {api_key}",
        "Prefer":        "return=representation",
    }
    resp = requests.delete(url, params={"city": f"eq.{city}"}, headers=headers)
    if resp.status_code not in (200, 204):
        print(f"Warning: could not delete existing tiles: {resp.status_code}", file=sys.stderr)
        return 0
    try:
        return len(resp.json())
    except Exception:
        return 0


def insert_tiles(tiles: list[dict], project: str, api_key: str, dry_run: bool) -> None:
    if dry_run:
        print(f"[DRY RUN] Would insert {len(tiles)} tiles:")
        for t in tiles[:5]:
            print(f"  {t['id']}  {t['bbox_south']},{t['bbox_west']} → {t['bbox_north']},{t['bbox_east']}")
        if len(tiles) > 5:
            print(f"  ... and {len(tiles) - 5} more")
        return

    url = f"https://{project}.supabase.co/rest/v1/tile_coverage"
    headers = {
        "apikey":        api_key,
        "Authorization": f"Bearer {api_key}",
        "Content-Type":  "application/json",
        "Prefer":        "resolution=ignore-duplicates",
    }

    batch_size = 100
    for i in range(0, len(tiles), batch_size):
        batch = tiles[i:i + batch_size]
        resp = requests.post(url, json=batch, headers=headers)
        if resp.status_code not in (200, 201):
            print(f"Error on batch {i // batch_size + 1}: {resp.status_code} {resp.text}",
                  file=sys.stderr)
            sys.exit(1)

    print(f"Inserted {len(tiles)} tiles for {tiles[0]['city']} into tile_coverage.")


def main():
    parser = argparse.ArgumentParser(
        description="Populate tile_coverage for a city with auto-sized tiles.",
        epilog="Tile size is chosen automatically based on OSM café density. Use --tile-size to override.",
    )
    parser.add_argument("--city",      required=True,
                        help="City name (any city worldwide)")
    parser.add_argument("--country",   default=None,
                        help="ISO 3166-1 alpha-2 country code for disambiguation (e.g. DE, AT, US)")
    parser.add_argument("--tile-size", type=float, default=None,
                        help="Override tile size in degrees (e.g. 0.02, 0.03, 0.05). Default: auto-detect.")
    parser.add_argument("--replace",   action="store_true",
                        help="Delete existing tiles for this city before inserting. Required when changing tile size.")
    parser.add_argument("--dry-run",   action="store_true",
                        help="Print tiles without inserting")
    args = parser.parse_args()

    api_key = os.environ.get("SUPABASE_KEY")
    if not api_key and not args.dry_run:
        print("SUPABASE_KEY environment variable not set.", file=sys.stderr)
        sys.exit(1)

    # 1. Resolve city bbox
    print(f"Looking up '{args.city}'" + (f" ({args.country})" if args.country else "")
          + " via Nominatim...")
    try:
        south, west, north, east, display_name = lookup_bbox(args.city, args.country)
    except Exception as e:
        print(f"Geocoding failed: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"Resolved: {display_name}")
    bbox = (south, west, north, east)

    # 2. Choose tile size
    if args.tile_size:
        tile_size = args.tile_size
        reason    = "manual override"
    else:
        print("Counting OSM cafés to choose tile size...")
        total = count_osm_cafes(bbox)
        if total is None:
            print("Warning: Overpass count failed — defaulting to 0.05°.", file=sys.stderr)
            tile_size, reason = 0.05, "Overpass count unavailable"
        else:
            tile_size, reason = pick_tile_size(total, bbox)

    mid_lat   = (south + north) / 2
    km_ns     = tile_size * 111
    km_ew     = tile_size * 111 * math.cos(math.radians(mid_lat))
    tiles     = generate_tiles(args.city, bbox, tile_size)

    print(f"Bbox:      {south},{west} → {north},{east}")
    print(f"Tile size: {tile_size}°  (~{km_ns:.1f} km N-S, ~{km_ew:.1f} km E-W)  [{reason}]")
    print(f"Grid:      {len(tiles)} tiles")

    if len(tiles) > MAX_TILES:
        print(f"Warning: {len(tiles)} tiles exceeds the safety cap of {MAX_TILES}. "
              f"The resolved bbox may be a region, not a city. "
              f"Try --country=XX to narrow the result.", file=sys.stderr)
        if not args.dry_run:
            confirm = input("Proceed anyway? [y/N] ").strip().lower()
            if confirm != "y":
                sys.exit(0)

    # 3. Optionally delete existing tiles
    if args.replace and not args.dry_run:
        deleted = delete_existing_tiles(args.city, SUPABASE_PROJECT, api_key or "")
        print(f"Deleted {deleted} existing tiles for {args.city}.")

    insert_tiles(tiles, SUPABASE_PROJECT, api_key or "", args.dry_run)


if __name__ == "__main__":
    main()
