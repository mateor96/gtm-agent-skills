# /enrich — Operating Runbook

## Quick start

```
/enrich status                          # check pending counts
/enrich profile --limit=2               # profile 2 leads (~5 min each)
/enrich vibe --limit=30                 # score 30 leads (~2 min total)
/enrich contact-person --limit=5        # extract 5 contacts (~1 min)
```

## Operating modes

### Interactive (one turn)
Type `/enrich` in Claude Code. One batch processes, turn ends.
Best for: spot checks, quality review, testing a new segment.

### Continuous (/loop)
```
/loop /enrich vibe --limit=30
```
Runs repeatedly. Already-processed leads are skipped automatically via `WHERE "Fit Score" IS NULL`.
Stop a loop: type anything in the prompt, or close the session.

**Throughput:** ~1 turn per 2–3 min for scoring (30 leads), ~1 turn per 5–10 min for profiling (2–3 leads with web research).

### Parallel bulk runs
For large backlogs, partition leads across multiple background agents:

```bash
# 1. Query leads via Supabase MCP (run this SQL in Claude Code):
#    SELECT id, "Name", "City", "Website", "Instagram", "Email", "Phone",
#           "Address", "Contact Person", "Fit Score", "Notes"
#    FROM YOUR_TABLE
#    WHERE "Notes" IS NULL OR length("Notes") < 200
#    ORDER BY created_at ASC LIMIT 400;
# Save the result as leads.json, then partition it:
python scripts/partition.py --input-file leads.json --agents 4 --out /tmp/enrich

# 2. Spawn agents (Claude Code background agents, one per partition)
# Each agent reads /tmp/enrich_agent_N.json and processes its slice
```

See `../../docs/parallel-agents.md` for the full pattern.

## Recommended sequence per segment

Work one segment at a time to get outreach-ready leads faster:

1. `/enrich profile --segment=<city> --limit=5` — build profiles
2. `/enrich vibe --limit=50` — score all leads in segment
3. `/enrich contact-person --limit=20` — extract contacts
4. Query DB: `WHERE "Fit Score" >= 3 AND "City" ILIKE '%<city>%'` → outreach list

## Lock files

Each agent acquires a lock at `.locks/agent-N.lock` before writing (single-agent runs use `.locks/agent-1.lock`). Prevents concurrent sessions from colliding on the same lead.

If a lock is stale (session crashed without cleanup):
```bash
rm -f .locks/*.lock
```

## Log files

Written to `.logs/agent-N-<ISO-date>.jsonl` (e.g. `.logs/agent-1-2026-05-23.jsonl`). One record per lead.
These are append-only and safe to inspect mid-run.

## Quality checks

### Fit score drift
After each scoring batch, check the distribution. Healthy baselines depend on your ICP — establish your own after the first 100 leads. If scores are clustering at one end, review the `fit-score.md` rubric.

### Profile quality
Pick 2–3 random profiles per batch and verify:
- Factual section contains verifiable facts, not inferences
- No invented names, awards, or quotes
- [YOUR_PRODUCT] FIT references specific signals, not generic praise
- Outreach angle is tactical, not generic ("reach out about wholesale")

Maintain 2–3 canonical reference profiles in your DB. Spot-check new profiles against them.

### Contact person quality
Spot-check written contacts in DB:
```sql
SELECT "Name", "Contact Person" FROM YOUR_TABLE
WHERE "Contact Person" IS NOT NULL
ORDER BY updated_at DESC LIMIT 20;
```
Format should be `Firstname Lastname, Role` — never a job title without a name.

## Stale lock cleanup

Before any bulk run, clear stale locks from previous sessions:
```bash
rm -f .locks/*.lock
```

## Incremental resumption

If a run stalls mid-batch, it's safe to restart. The SQL query filters by `IS NULL`, so already-written leads are automatically skipped. No deduplication needed.
