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
Read `prompts/icp.md` in full. Identify: active city, category filter (or all ICP primary categories), limit, source tier, country hint, confidence threshold (0.60 standard / 0.45 with `--permissive`), dry-run flag.
If `prompts/icp.md` contains any unfilled bracket placeholders (`[YOUR_PRODUCT]`, `[ICP_VENUE_TYPES]`, etc.), abort with: "Fill in `prompts/icp.md` before running /generate."

**2. Run status check.**
Execute the combined status view from `pending.sql`. Report: total leads, generated today/this week, awaiting enrichment, staleness warnings (generated > 48h ago with no Notes).

**3. Build city dedup snapshot.**
Run one SQL query to fetch all existing leads in the target city:
```sql
SELECT id, "Name", lower(trim("Name")) AS name_norm,
       "City", "Website",
       lower(trim(regexp_replace(coalesce("Website",''), '^https?://(www\.)?|/$', '', 'gi'))) AS url_norm,
       "Address"
FROM YOUR_TABLE
WHERE "City" ILIKE '%<city>%';
```
Hold this as an in-memory list for the duration of the run. Do not re-query unless the agent has inserted more than 20 leads during this session (refresh threshold).

**4. Discover candidates.**
Execute `prompts/discover.md`. Target 3× the `--limit` to account for pre-screen and dedup losses. Apply source tiers per the Source Strategy section. Collect a raw candidate list (JSON array).

**5. Pre-screen each candidate.**
For each candidate in order, execute `prompts/pre-screen.md` (1–2 fetches max). Accept if `pass: true AND confidence >= threshold`. Discard and log `"discarded"` if below threshold or flagged `closed` or `large_chain`. Stop pre-screening once the accepted pool reaches 2× `--limit`.

**6. Extract structured data.**
For each pre-screen-accepted candidate, execute `prompts/extract.md`. Output is a full lead record matching the DB schema. Discard and log `"extract_failed"` if extraction returns `extract_confidence < 0.50` or no name/city.

**7. Deduplicate.**
For each extracted record, check against the in-memory city snapshot:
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
   "Venue Type", "Instagram", "Source", created_at, updated_at)
VALUES
  ('<name>', '<city>', '<website>', '<address>', '<email>', '<phone>',
   '<venue_type>', '<instagram>', '<source_label>', NOW(), NOW())
ON CONFLICT DO NOTHING;
```
Escape all single quotes by doubling them (`'` → `''`).
Stop inserting once `--limit` inserts have succeeded (track `inserts_so_far`).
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
Valid `action` values: `"inserted"`, `"duplicate"`, `"discarded"`, `"extract_failed"`.
Skip in `--dry-run` mode.

**12. Report turn outcome.**
Print: inserts this run / pre-screen rejected / duplicates / extract failures / total candidates discovered.
Print total leads now in DB for this city.
Suggest next step: `/enrich profile --segment=<city> --limit=<n>`.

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
