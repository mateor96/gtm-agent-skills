# /generate — Lead Generation Skill

Discover new B2B venue prospects matching your ICP and write raw leads to your table.
Raw leads are then enriched by the `/enrich` skill.

## What it does

- Searches for venues by city and category using WebSearch, OpenStreetMap Overpass API, and editorial guides
- Pre-screens each candidate against your ICP (rejects chains, closed venues, wrong categories)
- Deduplicates against your existing leads table before inserting
- Writes one lead at a time — commit-after-every-lead, auditable JSONL log

## Argument grammar

```
/generate status                                   # pipeline counts
/generate --city=Hamburg --limit=30                # generate 30 Hamburg leads
/generate --city=Hamburg --category=specialty-cafe # filter to one category
/generate --city=Hamburg --source=osm --limit=50   # Overpass API sweep
/generate --city=Hamburg --source=editorial        # seed with editorial leads
/generate --city=Hamburg --limit=5 --dry-run       # preview without DB writes
```

## Output

Each generated lead is written to your leads table with:
- `Name`, `City`, `Website`, `Instagram`, `Address`, `Email`, `Phone` (best-effort)
- `Venue Type` (mapped to ICP categories)
- `Source` (e.g. `"web"`, `"osm"`, `"editorial"`)
- `Notes`, `Fit Score`, `Contact Person` left NULL for `/enrich` to fill

## Setup

1. Copy this folder into `.claude/skills/lead-generation/`
2. Find-replace: `YOUR_TABLE`, `YOUR_DB_PROJECT_ID`, `YOUR_PRODUCT`
3. Fill in `prompts/icp.md` — your product and ICP
4. Run `scripts/source-column.sql` to add the `"Source"` column to your table
5. Run `/generate status` to verify the connection
6. Run `/generate --city=<city> --limit=5 --dry-run` for a preview

Full setup guide: `runbook.md`
Schema migration: `scripts/source-column.sql`

## Design notes

- **ICP-driven:** all discovery, pre-screening, and extraction is configured via `prompts/icp.md` — the only file you edit per product
- **Commit after every lead:** no batch inserts; each lead is inserted individually so a crash never loses a partial batch
- **Dedup before every insert:** in-memory city snapshot + LLM fuzzy check; `ON CONFLICT DO NOTHING` as safety net
- **No hallucination:** aggregator URLs are nulled, inferred emails are never written, missing fields stay null
- **Works alongside /enrich:** generate first, enrich second — the two skills share the same table and never collide on locks

## Sources

| Source | Tier | Notes |
|---|---|---|
| WebSearch + ICP queries | 1 | Default; best quality/effort ratio |
| OpenStreetMap Overpass API | 1 | Best coverage; good for DE/AT/CH/NL |
| Editorial city guides | 1 | Best lead quality; pre-screened venues |
| Yelp / TripAdvisor (snippets only) | 2 | Fallback; WebSearch `site:` queries only |
| Google Maps Places API | — | Not in v1 (requires billing key) |
| Instagram | — | Not in v1 (requires Graph API) |
| LinkedIn | — | Not in v1 (not venue-indexed) |
