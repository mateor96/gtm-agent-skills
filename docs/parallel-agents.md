# Parallel Agent Pattern

Running multiple enrichment agents simultaneously is the primary lever for throughput. This document explains the pattern and why each design decision exists.

## The problem

Web research takes time. A single agent enriching 2–3 leads per turn at ~5 minutes per turn processes 600 leads per 24-hour session — too slow for a database of 5,000+ leads.

## The solution: partitioned parallel agents

Split leads into N non-overlapping slices. Spawn N background agents. Each agent owns its slice exclusively. No lead is ever touched by two agents.

```
10,000 leads
    │
    ├── Agent 1: leads 1–100
    ├── Agent 2: leads 101–200
    ├── Agent 3: leads 201–300
    └── Agent 4: leads 301–368
```

4 agents × ~100 leads each → 4× throughput. Practically: 368 leads in the same time one agent would do 90.

## Step-by-step

### 1. Query and partition

Run the target query via the Supabase MCP (`execute_sql`) and save the result as JSON:

```sql
SELECT id, "Name", "City", "Venue Type", "Website", "Instagram",
       "Email", "Phone", "Address", "Contact Person", "Fit Score", "Notes"
FROM YOUR_TABLE
WHERE "Notes" IS NULL OR length("Notes") < 200
ORDER BY created_at ASC
LIMIT 400;
```

Then partition the saved JSON:

```bash
python skills/lead-enrichment/scripts/partition.py \
  --input-file leads.json \
  --agents 4 \
  --out /tmp/enrich
```

Output: `/tmp/enrich_agent_1.json` through `/tmp/enrich_agent_4.json`

For simple IS NULL filters, the REST mode also works without a pre-query step:

```bash
python skills/lead-enrichment/scripts/partition.py \
  --project YOUR_PROJECT_ID \
  --null-column Notes \
  --agents 4 \
  --limit 400 \
  --out /tmp/enrich
```

### 2. Clear stale locks

```bash
rm -f .locks/*.lock
```

### 3. Spawn background agents

In Claude Code, spawn one agent per partition file with `run_in_background: true`. Each agent prompt must include:

- The path to its partition file (`/tmp/enrich_agent_N.json`)
- Its agent number (for lock file naming: `agent-N.lock`)
- The DB project ID and table name
- The enrichment instructions (from SKILL.md and prompts)
- **Critical:** "COMMIT AFTER EVERY SINGLE LEAD. Research one lead, write to DB, log it, then move to the next."

### 4. Monitor and collect

Background agents notify when complete. Check partial output files if you need mid-run status.

Each agent writes its own log: `.logs/agent-N-<ISO-date>.jsonl`

## Why per-agent lock files, not one shared lock?

A single shared lock (`full.lock`) would serialize all agents — only one could write at a time, eliminating the parallelism benefit.

Per-agent locks (`agent-1.lock`, `agent-2.lock`) ensure:
- Each agent serializes its own writes (no double-write from the same agent)
- Agents never block each other (they own different lead slices)
- A crashed agent doesn't block others (only its own lock is stale)

## The commit-after-every-lead rule

**The most important rule in the entire pattern.**

Agents that gather all data first, then write all at once, stall. The model accumulates a large context (100 research results), then tries to emit 100 SQL statements in one output — and times out or loses coherence.

The correct pattern:
```
research lead 1 → write lead 1 to DB → log it → research lead 2 → write lead 2 → ...
```

This keeps the per-lead context small, writes are atomic and recoverable, and if the agent stalls on lead 47, leads 1–46 are already safely in the DB.

## Throughput reference

Measured on a typical run (Claude Sonnet, web research enabled):

| Mode | Leads/turn | Min/turn | Leads/hour |
|---|---|---|---|
| Full profile (web research) | 2–3 | 5–10 | ~18–36 |
| Fit scoring only | 30 | 2–3 | ~600 |
| Contact extraction only | 5–10 | 3–5 | ~90–120 |

With 4 parallel agents, multiply leads/hour by ~3.5× (some overhead from context management).

## Failure modes and recovery

| Symptom | Cause | Fix |
|---|---|---|
| Agent stops mid-batch | Stall on bulk write | Already-written leads safe in DB; restart with same partition, already-done leads auto-skipped |
| `Lock already exists` | Previous session crashed | `rm .locks/agent-N.lock` |
| Duplicate entries in log | Agent restarted after partial run | Harmless — log is for audit, DB is the source of truth |
| Agent writes wrong leads | Partition overlap | Never happens if partition.py is used; check your manual partition logic if splitting by hand |
