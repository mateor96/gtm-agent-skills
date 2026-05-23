# /enrich — Lead Enrichment Skill

Enrich a leads table with research-backed profiles, fit scores, and decision-maker contacts.

Configure the placeholders below before use:
- `YOUR_DB_PROJECT_ID` — your Supabase (or other MCP-connected DB) project ID
- `YOUR_TABLE` — your leads table name (default: `public.leads`)
- `YOUR_PRODUCT` — your product name, used in fit scoring and outreach angle

## Argument grammar

```
/enrich                                  # auto: check pending counts, pick next task
/enrich status                           # show pending counts for all 3 tasks
/enrich profile                          # profile task, default batch
/enrich profile --limit=2                # profile exactly 2 leads
/enrich profile --segment=<value>        # filter by city: WHERE "City" ILIKE '%<value>%'
/enrich vibe                             # fit scoring task, default batch 30
/enrich vibe --limit=50
/enrich contact-person                   # contact extraction task, default batch 5
/enrich contact-person --limit=10
/enrich --dry-run                        # plan without writing to DB
```

## Core principle: enrich the whole lead, not one column at a time

For each lead, write **all missing columns in a single UPDATE**: Notes, Fit Score, and Contact Person together. Never split a lead across turns. The goal is to take a lead from raw to outreach-ready in one pass.

**Per-lead checklist:**
- `Notes` (NULL or thin) → research + write full 5-section profile
- `Fit Score` (NULL) → score 1–4 from the completed Notes
- `Contact Person` (NULL) → extract from website Impressum/About/Team page
- `Venue Type` / segment column → correct if research contradicts the current value
- All written in one `UPDATE` with `updated_at = NOW()`

## Dependency order

`Notes` must exist before `Fit Score` can be assigned. Within a single lead pass: research → profile → score → contact → one UPDATE.

## Execution steps

1. **Check pending counts.** Run the three queries in `skills/lead-enrichment/pending.sql`. Report counts.

2. **Fetch leads.** Use the query matching the active task:

   **profile** (default — leads missing or thin Notes):
   ```sql
   SELECT id, "Name", "City", "Venue Type", "Website", "Instagram",
          "Email", "Phone", "Address", "Contact Person", "Fit Score", "Notes"
   FROM YOUR_TABLE
   WHERE ("Notes" IS NULL OR length("Notes") < 200)
   ORDER BY created_at ASC
   LIMIT <batch_size>;
   ```

   **vibe** (score leads that already have Notes):
   ```sql
   SELECT id, "Name", "City", "Website", "Fit Score", "Notes"
   FROM YOUR_TABLE
   WHERE length("Notes") >= 200
     AND "Fit Score" IS NULL
   ORDER BY created_at ASC
   LIMIT <batch_size>;
   ```

   **contact-person** (extract contacts for scored leads):
   ```sql
   SELECT id, "Name", "City", "Website", "Instagram", "Contact Person"
   FROM YOUR_TABLE
   WHERE "Contact Person" IS NULL
   ORDER BY created_at ASC
   LIMIT <batch_size>;
   ```

   **auto** (full pass — all three missing, prioritize least enriched):
   ```sql
   SELECT id, "Name", "City", "Venue Type", "Website", "Instagram",
          "Email", "Phone", "Address", "Contact Person", "Fit Score", "Notes"
   FROM YOUR_TABLE
   WHERE ("Notes" IS NULL OR length("Notes") < 200)
     AND "Fit Score" IS NULL
     AND "Contact Person" IS NULL
   ORDER BY created_at ASC
   LIMIT <batch_size>;
   ```

2.5. **Pre-check each lead for closure** (profile task only). Run `prompts/pre-check.md` (1–2 fetches). If `worth_enriching: false`:
   - Write a minimal Notes entry containing the closure flag phrase and "verify before outreach"
   - Set Fit Score to 1
   - Skip full research, proceed to step 6

3. **Research each lead:**
   - Fetch homepage → About/Über → Impressum/Legal/Mentions légales/Colofon → Menu/Products
   - Fetch Instagram/LinkedIn bio if present
   - Web search `"<Name>" "<City>" review`
   - Stop after ~4 page fetches per lead

4. **Compose outputs:**
   - 5-section Notes profile → see `prompts/profile.md`
   - Fit Score 1–4 → see `prompts/fit-score.md`
   - Contact Person → see `prompts/contact-person.md` (confidence ≥ 0.70 only)

5. **Acquire lock.** Check `.locks/agent-1.lock` (or `agent-N.lock` for parallel runs). If it exists and is less than 2 hours old, abort. Otherwise write it with the current ISO timestamp.

6. **Write results.** One UPDATE per lead:
   ```sql
   UPDATE YOUR_TABLE
   SET "Notes" = '...', "Fit Score" = N, "Contact Person" = '...', updated_at = NOW()
   WHERE id = '...';
   ```
   Escape all single quotes by doubling them (`'` → `''`).
   In `--dry-run` mode: print intended writes, skip UPDATE and lock.

7. **Release lock.** Delete `.locks/agent-1.lock` (or your agent's lock file).

8. **Append JSONL log.** Path: `.logs/agent-N-<ISO-date>.jsonl` (e.g. `.logs/agent-1-2026-05-23.jsonl`). One record per lead:
   ```json
   {"ts":"...","id":"...","name":"...","action":"written","notes_length":1240,"fit_score":4,"contact_person":"Anna Weber, Owner"}
   ```

9. **Report turn outcome.** Per-lead summary: name → fit score, contact found/not found, notes length.

## Lock file

Path: `.locks/agent-1.lock` (single agent) or `.locks/agent-N.lock` (parallel agents)
Content: ISO timestamp (e.g. `2026-05-08T20:00:00.000Z`)

Always use per-agent locks so parallel runs never share a lock file. Even for a single-agent run, name it `agent-1.lock` to keep cleanup commands consistent.

## Default batch sizes

| Mode | Default | Max |
|---|---|---|
| Full (Notes + Score + Contact) | 2 | 3 |
| Score only (pre-profiled leads) | 30 | 50 |
| Contact only | 5 | 10 |

## Status command

`/enrich status` — run `pending.sql`, print a table. No other action.

## Parallel execution

For bulk runs, partition leads across multiple background agents. See `scripts/partition.py` and `../../docs/parallel-agents.md`.
