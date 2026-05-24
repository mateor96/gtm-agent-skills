# /generate — Operating Runbook

## Quick start

```
/generate status                                   # check pipeline counts
/generate --city=Hamburg --limit=10 --dry-run      # preview without writing
/generate --city=Hamburg --limit=30                # generate 30 Hamburg leads
/generate --city=Hamburg --source=osm --limit=50   # sweep with Overpass coverage
/generate --city=Hamburg --source=editorial        # seed with high-quality editorial leads
```

## First-time setup (under 20 minutes)

**Step 1 (5 min):** Copy `skills/lead-generation/` into your project's `.claude/skills/` directory.
Do the global find-replace (same as `/enrich`):
- `YOUR_TABLE` → your leads table name
- `YOUR_DB_PROJECT_ID` → your Supabase project ID
- `YOUR_PRODUCT` → your product name

**Step 2 (5 min):** Open `prompts/icp.md`. Fill in:
- `YOUR_PRODUCT` section — product name and description
- `ICP_VENUE_TYPES` primary — your 3–5 key venue categories
- `ICP_GEOGRAPHY` — your target markets in priority order
The other sections (search queries, editorial sources, signals) can be filled iteratively after the first run.

**Step 3 (2 min):** Add the `"Source"` column to your leads table.
Run `scripts/source-column.sql` via Supabase MCP `execute_sql` or the Supabase dashboard.

**Step 4 (2 min):** Run `/generate status`. If it returns counts without error, the connection is working.

**Step 5 (5 min):** Run `/generate --city=<your first city> --limit=5 --dry-run`.
Review the 5 printed candidates. Are they the right venue types? If not, tighten `ICP_EXCLUSIONS` in `icp.md`.

**Step 6:** Run without `--dry-run`. Your first leads are in the DB.

---

## Recommended cadence

### Per city

1. `/generate --city=<city> --source=editorial --limit=15` — seed with the best venues first (editorial = pre-screened for quality)
2. `/generate --city=<city> --limit=30` — fill out with WebSearch (default Tier 1)
3. `/generate --city=<city> --source=osm --limit=50` — sweep for full coverage (Overpass = exhaustive but noisier)
4. `/enrich profile --segment=<city> --limit=5` — begin enrichment
5. Check quality, then continue with more enrichment

### Multi-city

Work one city at a time. Do not generate 10 cities before enriching any — leads go stale (venues close, contacts change).

- Recommended: never let `awaiting_enrichment` exceed 200 leads
- Generate 30–50 per city for major cities (Berlin, Hamburg, Munich, Vienna, Amsterdam)
- Generate 15–25 per city for mid-size cities (Nuremberg, Graz, Bern)

### When is a city "done" for generation?

A city is generation-complete when:
- You have 50+ leads in that city, OR
- Two consecutive runs produce fewer than 5 new (non-duplicate) inserts

The second signal means the sources are saturated for that city and category. Move to the next city.

---

## Source selection guide

| When | Use |
|---|---|
| Starting a new city | `--source=editorial` first (best quality leads) |
| Maximum coverage | `--source=osm` (exhaustive, but expect more noise) |
| Default balanced run | No `--source` flag (auto: WebSearch → OSM → editorial) |
| Markets with weak OSM | `--source=web` (UK, US, FR outside Paris) |
| Filling gaps after OSM | No flag (WebSearch fills what OSM misses) |

---

## Generate → Enrich pipeline

After generation, hand off to `/enrich`:

```bash
# Option 1: enrich directly (interactive)
/enrich profile --segment=Hamburg --limit=5

# Option 2: bulk enrich via partitioner
python scripts/export-generated.py \
  --project YOUR_DB_PROJECT_ID \
  --since 2026-05-24 \
  --out /tmp/generated-leads.json

python ../lead-enrichment/scripts/partition.py \
  --input-file /tmp/generated-leads.json \
  --agents 4 --out /tmp/enrich

# Then spawn 4 background agents, each reading its partition file
```

---

## Quality checks

After each generation run, spot-check 3 random inserted rows:
1. Visit the venue's website — does it exist and match the category?
2. Is it independent (not a franchise)?
3. Is the `"Source"` column populated correctly?

After first 100 candidates, review the skip log (`.logs/generate-agent-1-<date>.jsonl`):
```bash
grep '"action":"discarded"' .logs/generate-agent-1-*.jsonl | jq -r '.reason' | sort | uniq -c
```
If >30% of discards are `wrong_category`, tighten `ICP_SEARCH_QUERIES` in `icp.md`.

Dedup audit (run after any large batch):
```sql
SELECT "Name", "City", COUNT(*) AS occurrences
FROM YOUR_TABLE
GROUP BY "Name", "City"
HAVING COUNT(*) > 1
ORDER BY occurrences DESC;
```
Any result here is a dedup miss. Delete the newer row (keep the `MIN(created_at)` one).

---

## Lock files

Each `/generate` session acquires `.locks/generate-agent-1.lock` (single agent) or
`.locks/generate-agent-N.lock` (parallel agents). This namespace does not collide with
`/enrich` locks (`.locks/agent-N.lock`) — both skills can run simultaneously.

If a lock is stale (session crashed without cleanup):
```bash
rm -f .locks/generate-*.lock
```

---

## Log files

Written to `.logs/generate-agent-N-<ISO-date>.jsonl`. One record per candidate:
- `"action":"inserted"` — lead written to DB
- `"action":"duplicate"` — matched an existing row, skipped
- `"action":"discarded"` — failed pre-screen (with `flags` array)
- `"action":"extract_failed"` — extraction confidence too low

Append-only and safe to inspect mid-run.

---

## Failure recovery

### Overpass returns 0 results or HTTP 429

What you see: discovery reports 0 candidates from OSM source.
Recovery:
```
/generate --city=<city> --source=web --limit=30
```
Fall back to WebSearch for this city. For future Overpass runs, use a smaller bbox
or check the city name on nominatim.openstreetmap.org for the exact OSM `name` value.

### Stale lock

What you see: `/generate` aborts with "Lock held by another session."
Recovery:
```bash
rm -f .locks/generate-*.lock
```

### Pre-screen too aggressive (many skips)

What you see: run reports 40 candidates but only inserts 3. Log shows many `wrong_category` discards.
Recovery:
1. Run `--dry-run` and review the skip reasons in the printed output.
2. Open `prompts/icp.md`. Soften or remove overly broad exclusion signals.
3. Re-run without `--dry-run`.

### Duplicate surge after large batch

What you see: dedup audit query returns rows with `COUNT(*) > 1`.
Recovery — remove duplicates, keeping the oldest:
```sql
DELETE FROM YOUR_TABLE
WHERE id IN (
  SELECT id FROM (
    SELECT id,
           ROW_NUMBER() OVER (PARTITION BY lower("Name"), lower("City") ORDER BY created_at ASC) AS rn
    FROM YOUR_TABLE
  ) t
  WHERE rn > 1
);
```

### No-web-presence leads (enrichment can't find website)

What you see: `/enrich` logs "No web presence detected" for several generated leads.
Cause: Overpass returned OSM nodes with `name` but no `website` tag.
Recovery for future runs:
```
/generate --city=<city> --source=editorial --limit=20
```
Editorial sources yield venues with confirmed web presence. Mix editorial with OSM runs.

---

## Not in v1

- `--hashtag` (Instagram hashtag discovery requires Instagram Graph API approval)
- LinkedIn discovery (login wall, not indexable without API)
- Google Maps Places API (requires billing-enabled API key)

These are candidates for v2 if the above API access is available.
