# /generate — Lead Generation Skill

Discover new B2B venue prospects matching your ICP and write raw leads to your table.
Configure the placeholders below before use:
- `YOUR_DB_PROJECT_ID` — your Supabase project ID
- `YOUR_TABLE` — your leads table name (e.g. `public.leads`)
- `YOUR_PRODUCT` — your product name, used in logging and prompt context

## Argument grammar

```
/generate                                          # auto: run status, then generate for a pending city
/generate status                                   # show pipeline counts, no other action
/generate --city=Hamburg                           # discover venues in this city, default batch 30
/generate --city=Hamburg --category=specialty-cafe # filter to one venue category
/generate --city=Hamburg --limit=50                # max new inserts this run (default: 30, max: 100)
/generate --city=Hamburg --source=osm              # force source tier: web | osm | editorial
/generate --city=Hamburg --country=DE              # hint for ambiguous city names
/generate --city=Hamburg --permissive              # lower confidence threshold (0.45 vs 0.60)
/generate --city=Hamburg --dry-run                 # discover + pre-screen, print candidates, no DB writes
/generate --city=Hamburg --limit=5 --dry-run       # dry-run with limit
/generate --city=Berlin --tile                     # next pending tile, OSM-only (requires tile_coverage table)
/generate --city=Berlin --tile=52.45_13.40         # specific tile by ID
```

**Flag defaults:**

| Flag | Default | Notes |
|---|---|---|
| `--limit` | 30 | Max new inserts per run |
| `--category` | all ICP primary categories from `prompts/icp.md` | Override with one category string |
| `--source` | auto (Tier 1 → Tier 2 if needed) | Force: `web`, `osm`, `editorial` |
| `--country` | inferred from city name | ISO 3166-1 alpha-2 |
| `--permissive` | false | Confidence threshold: 0.60 standard, 0.45 permissive |
| `--dry-run` | false | No DB writes, no lock, no log |
| `--tile` | off | Tile mode: pick next pending tile for city, OSM bbox query only. Pass a tile ID (`--tile=52.45_13.40`) to target a specific tile. Requires `tile_coverage` table — run `scripts/create-tile-coverage.sql` and `scripts/generate-tiles.py` first. |

**Not in v1:** `--hashtag` (requires Instagram Graph API), `--segment` (Segment column not written at insert time).

## Core principle

Collect → pre-screen → deduplicate → extract → insert one at a time. Never write a lead that has not passed pre-screen and dedup. Never enrich during generation — that is `/enrich`'s job.

## Configuration checklist

Before first run:
1. Fill in `prompts/icp.md` — your product, venue categories, fit signals, markets, search queries
2. Run `scripts/source-column.sql` against your DB to add the `"Source"` column
3. Verify MCP connection: run `/generate status`

## Execution steps

**1. Parse arguments and load ICP.**
Read `prompts/icp.md` in full. Identify: active city, category filter (or all ICP primary categories), limit, source tier, country hint, confidence threshold (0.60 standard / 0.45 with `--permissive`), dry-run flag, tile mode flag.
If `prompts/icp.md` contains any unfilled bracket placeholders (`[YOUR_PRODUCT]`, `[ICP_VENUE_TYPES]`, etc.), abort with: "Fill in `prompts/icp.md` before running /generate."

**Tile mode** (when `--tile` is set): OSM is the only source for this run. Steps 4a–4c (WebSearch and saturation check) are skipped entirely. The run always proceeds directly to an Overpass bbox query for the claimed tile.

**2. Run status check.**
Execute the combined status view from `pending.sql`. Report: total leads, generated today/this week, awaiting enrichment, staleness warnings (generated > 48h ago with no Notes).

**3. Build city dedup snapshot.**
Run one SQL query to fetch all existing leads in the target city:
```sql
SELECT id, "Name", lower(trim("Name")) AS name_norm,
       "City", "Website",
       lower(trim(regexp_replace(coalesce("Website",''), '^https?://(www\.)?|/$', '', 'gi'))) AS url_norm,
       "Address", "OSM ID"
FROM YOUR_TABLE
WHERE "City" ILIKE '%<city>%';
```
Hold this as an in-memory list for the duration of the run. Do not re-query unless the agent has inserted more than 20 leads during this session (refresh threshold).

**If `--tile` is active — claim the tile:**
```sql
UPDATE public.tile_coverage
SET status = 'in_progress', updated_at = NOW()
WHERE id = (
  SELECT id FROM public.tile_coverage
  WHERE city ILIKE '%<city>%' AND status = 'pending'
  ORDER BY id ASC
  LIMIT 1
)
RETURNING id, bbox_south, bbox_west, bbox_north, bbox_east;
```
If `--tile=<id>` was provided, claim that specific tile. If no pending tile exists, abort: "No pending tiles for <city>. Run `python scripts/generate-tiles.py --city=<city>` first." Store the claimed tile's bbox for use in the Overpass query. Skip if `--dry-run`.

**4. Discover candidates with inline saturation check.**

**Phase 4a — Initial WebSearch batch (skip if `--source=osm` or `--source=editorial`):**
Execute 2–3 ICP query templates from `icp.md` via WebSearch. Collect the first 10–15 raw candidates.

**Phase 4b — Quick saturation check:**
For each of the first 10 candidates, run a name/URL match against the in-memory city snapshot (step 3). No web fetches — snapshot lookup only.

Before comparing names, normalize both the candidate name and the snapshot `name_norm`:
- Lowercase and collapse whitespace
- Strip legal suffixes: GmbH, UG, Ltd, BV, SAS, SARL, Inc., LLC, GbR (case-insensitive, with or without trailing dot)
- Fold accented/special characters for your target markets (e.g. DE/AT/CH: ß→ss, ä→ae, ö→oe, ü→ue; FR: é→e, è→e, ç→c; adapt to your `ICP_GEOGRAPHY`)
- Fold `café→cafe`; strip leading/trailing punctuation

Compute: `duplicate_rate = duplicates_found / candidates_checked`

If `duplicate_rate < 0.60`: continue with remaining WebSearch queries and skip to phase 4e.

**Phase 4c — Category-gap check (runs only when duplicate_rate ≥ 0.60):**
Before switching sources, identify which ICP primary categories have **fewer than 2 existing leads** in the city snapshot. Run 1–2 WebSearch queries targeting those underrepresented categories specifically — use the category's ICP search query template from `icp.md` with the active city (e.g. if `wellness_studio` has 0 leads, run the wellness query for that city).
Re-compute duplicate_rate on these category-targeted results.
- If rate < 0.60: continue with category-targeted WebSearch; skip OSM switch.
- If rate still ≥ 0.60: proceed to phase 4d.

**Phase 4d — OSM switch:**
Look up the active city's market in `prompts/icp.md` under `ICP_GEOGRAPHY`. Read the `Overpass coverage` value (HIGH / MEDIUM / LOW).
- Print: `"[City] showing X% duplicate rate — switching to OSM for deeper coverage."`
- If coverage is MEDIUM or LOW: also print: `"Note: OSM coverage for this market is [level] — candidate volume may be lower than in HIGH-coverage markets."`
- Log: `{"action":"source_switch","reason":"duplicate_rate","rate":<X>,"from":"web","to":"osm","osm_coverage":"<level>"}`
- Switch active source to OSM for all remaining discovery in this run.

**Phase 4e — Fill candidate pool:**
Continue collecting from the active source until the raw candidate pool reaches 3× `--limit`. Apply source tiers per the Source Strategy section.

**5. Pre-screen each candidate.**
For each candidate in order, execute `prompts/pre-screen.md` (1–2 fetches max). Accept if `pass: true AND confidence >= threshold`. Discard and log `"discarded"` if below threshold or flagged `closed` or `large_chain`. Stop pre-screening once the accepted pool reaches 2× `--limit`.

**6. Extract structured data.**
For each pre-screen-accepted candidate, execute `prompts/extract.md`. Output is a full lead record matching the DB schema. Discard and log `"extract_failed"` if extraction returns `extract_confidence < 0.50` or no name/city.

**7. Deduplicate.**
For each extracted record, check against the in-memory city snapshot:
- **OSM ID match** (candidate has `osm_id` AND snapshot contains a lead with `"OSM ID" = osm_id`): discard, log `"duplicate"` with `match: "osm_id"`. Skip all other checks.
- Exact URL match (url_norm == url_norm): discard, log `"duplicate"`.
- Exact name match (name_norm == name_norm): discard, log `"duplicate"`.
- Fuzzy name match (edit distance ≤ 2, same city): run one disambiguation WebSearch. If same venue confirmed: discard. If distinct or inconclusive: accept (err toward insertion; `/enrich` pre-check catches real duplicates).
- No match: accept as new.

After each successful insert in step 9, add the new record to the in-memory snapshot immediately to prevent within-session self-collision. If session inserts > 20 leads, re-fetch the city snapshot from DB.

**8. Acquire lock.**
Check `.locks/generate-agent-1.lock` (or `.locks/generate-agent-N.lock` for parallel runs).
If it exists and is less than 2 hours old, abort with: "Lock held by another session. Run `rm -f .locks/generate-*.lock` to clear stale locks."
Otherwise write current ISO timestamp to the lock file.
Skip in `--dry-run` mode.

**9. Write results.**
For each accepted, non-duplicate, extracted record — one INSERT:
```sql
INSERT INTO YOUR_TABLE
  ("Name", "City", "Website", "Address", "Email", "Phone",
   "Venue Type", "Instagram", "Source", "OSM ID", created_at, updated_at)
VALUES
  ('<name>', '<city>', '<website>', '<address>', '<email>', '<phone>',
   '<venue_type>', '<instagram>', '<source_label>', '<osm_id_or_null>', NOW(), NOW())
ON CONFLICT DO NOTHING;
```
Set `"OSM ID"` to the node's `osm_id` when `source_label = "osm"`, otherwise `NULL`.
Escape all single quotes by doubling them (`'` → `''`).
Stop inserting once `--limit` inserts have succeeded (track `inserts_so_far`).
Skip in `--dry-run` mode.

**9b. Mark tile done (tile mode only).**
After all inserts, update the claimed tile:
```sql
UPDATE public.tile_coverage
SET status = 'done',
    nodes_found = <total_osm_nodes_from_overpass>,
    leads_inserted = <inserts_this_run>,
    scraped_at = NOW(),
    updated_at = NOW()
WHERE id = '<tile_id>';
```
If the Overpass query failed (step 4e returned 0 nodes due to error, not genuine emptiness): set `status = 'failed'` instead so the tile can be retried.
Skip in `--dry-run` mode.

**10. Release lock.**
Delete `.locks/generate-agent-N.lock`.
Skip in `--dry-run` mode.

**11. Append JSONL log.**
Path: `.logs/generate-agent-N-<ISO-date>.jsonl` (e.g. `.logs/generate-agent-1-2026-05-24.jsonl`).
One record per candidate processed:
```json
{"ts":"2026-05-24T14:00:00.000Z","name":"Café Blume","city":"Berlin","action":"inserted","source":"osm","website":"https://cafeblume.de","confidence":0.82}
{"ts":"...","name":"Starbucks Mitte","city":"Berlin","action":"discarded","source":"web","flags":["large_chain"],"confidence":0.95}
{"ts":"...","name":"Cafe Blume GmbH","city":"Berlin","action":"duplicate","source":"editorial","match":"url_norm"}
{"ts":"...","name":"","city":"Berlin","action":"extract_failed","source":"web","reason":"aggregator_url"}
```
Valid `action` values: `"inserted"`, `"duplicate"`, `"discarded"`, `"extract_failed"`, `"source_switch"`.
Skip in `--dry-run` mode.

**12. Report turn outcome.**
Print: inserts this run / pre-screen rejected / duplicates / extract failures / total candidates discovered.
Print total leads now in DB for this city.
If tile mode: print tile progress — `"Berlin: X / Y tiles done (Z%)"` — and suggest: `/generate --city=<city> --tile` for the next tile.
Otherwise suggest: `/enrich profile --segment=<city> --limit=<n>`.

## Lock file

Path: `.locks/generate-agent-1.lock` (single agent) or `.locks/generate-agent-N.lock` (parallel agents)
Content: ISO timestamp (e.g. `2026-05-24T14:00:00.000Z`)
Stale threshold: 2 hours
Cleanup: `rm -f .locks/generate-*.lock`

This namespace never collides with `/enrich` locks (`.locks/agent-N.lock`). Both skills can run in parallel safely.

## Default batch sizes

| Source mode | Default limit | Max |
|---|---|---|
| Web search (organic) | 30 | 50 |
| OSM / Overpass API | 50 | 100 |
| Editorial scrape | 20 | 40 |
| Auto (Tier 1 mix) | 30 | 100 |

## Status command

`/generate status` — run the combined status view from `pending.sql`. Print the result. No other action.

## Source strategy

**Tier 1 — run first (no API key required):**
- WebSearch with ICP query templates from `icp.md`
- OpenStreetMap Overpass API via WebFetch (`overpass-api.de/api/interpreter`)
- Editorial guides from `icp.md` `ICP_EDITORIAL_SOURCES` — fetch list page, extract venue names

**Auto-switch to OSM:** When WebSearch duplicate rate ≥ 60% (step 4b–4d), the agent first tries category-targeted WebSearch for underrepresented ICP categories, then falls back to OSM. OSM is blind to editorial popularity and surfaces venues with no web presence, new openings, and niche operators that search engines don't index. The switch log entry includes the market's `Overpass coverage` level from `icp.md` so you can set expectations for candidate volume. Bypass with `--source=web` to force WebSearch only, or `--source=osm` to skip WebSearch entirely.

**Tier 2 — use only if Tier 1 yields < 2× limit after pre-screen (max 2 searches total):**
- `site:yelp.com "<city>" "<category>"` via WebSearch — snippets only, never fetch Yelp pages
- `site:tripadvisor.com "<city>" "<category>"` via WebSearch — snippets only

**Excluded from v1:**
- Google Maps Places API (requires billing key)
- Instagram hashtag/location scraping (requires Graph API)
- LinkedIn (no venue indexing, login wall)
- Direct Yelp / TripAdvisor page fetches (cookie walls, JS rendering)

## Parallel execution

For bulk multi-city runs, partition the city list across multiple background agents:
```bash
python scripts/generate-partition.py --cities-file cities.json --agents 3 --out /tmp/generate
# Each agent reads /tmp/generate_agent_N.json and calls /generate for its cities
```
Always partition by city, never within the same city — two agents discovering the same city simultaneously can race past dedup. See `../../docs/parallel-agents.md`.
