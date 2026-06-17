# /outreach — Operating Runbook

## Quick start

```
/outreach status                          # see counts per stage
/outreach pick --segment=cafe --limit=5   # draft 5 cafés in Gmail
# (review drafts in Gmail, edit if needed, hit Send)
/outreach sync                            # 1 hour later — detect sends, replies
/outreach followup --limit=5              # next day — draft 7-day nudges
```

## The flow at a glance

1. **Pick + draft.** `/outreach pick` queries eligible leads, generates
   personalized emails, creates drafts in `[YOUR_OUTREACH_INBOX]`. Nothing
   is sent.

2. **Review + send.** Open Gmail, skim the drafts, edit anything that
   feels off, hit Send. Operators sharing one inbox all work from the same
   drafts.

3. **Sync.** Periodically run `/outreach sync`. It reads the Gmail
   threads, finds sent messages, replies, and bounces, and updates the
   database accordingly.

4. **Followup.** After 7 days, `/outreach followup` drafts a second-touch
   in the same Gmail thread. Run the cycle again.

5. **Dormant.** After two followups with no reply, leads go to
   `lead_status='dormant'` automatically.

## First-time setup

Per operator (each does this on their own machine):

1. Install Claude Code.
2. Open the project folder.
3. Connect the Gmail MCP to `[YOUR_OUTREACH_INBOX]`. Use an app password
   (not the main password), generated at
   `myaccount.google.com → Security → App passwords`.
4. Set the env var (in your shell rc):
   ```bash
   export OUTREACH_OPERATOR=[OPERATOR_A]   # or [OPERATOR_B]
   ```
5. Verify with `/outreach status`. If it returns a table, you're set.

## Eligibility filter

The default filter is in `eligible.sql`. Roughly:

- `lead_status = 'new'`
- has email
- `Fit Score >= 3`
- `Notes` ≥ 400 chars
- not on `do_not_contact` list

To narrow: `/outreach pick --segment=cafe --city=Munich --limit=10`.

## Locks

`/outreach pick` and `/outreach followup` hold a lock at
`.locks/outreach.lock`. Prevents two concurrent sessions from racing. If a
session crashes mid-batch:

```bash
rm .locks/outreach.lock
```

The lock auto-expires after 30 minutes anyway.

## Logs

`logs/outreach-<ISO>.jsonl` — JSONL, one record per action. Gitignored.
Browse with `jq` or by date.

## Status values

| value | meaning |
|---|---|
| `new` | never touched by outreach |
| `drafted` | Gmail draft exists, awaiting human review + send |
| `contacted` | email actually sent (detected by sync) |
| `followup_drafted` | followup draft exists, awaiting send |
| `replied` | inbound reply received (see classification) |
| `bounced` | delivery failure |
| `dormant` | 2 followups + 7 days silence, recheck in 90 days |

`lead_status='replied'` is broad. Drill into the events table for the
classification (positive / negative / oof / other).

## What to do when …

### A positive reply comes in
`/outreach sync` surfaces it prominently in the summary. Open the thread
in Gmail and reply manually. Don't try to automate this step — every
positive reply is the start of a real conversation.

### A negative reply comes in
Sync flips `do_not_contact = true` for that lead. They're permanently
excluded from future batches. No further action needed.

### A bounce comes in
Check the venue's website for a current email address. If it changed:
```sql
UPDATE YOUR_TABLE SET "Email" = '<new>', lead_status = 'new'
WHERE id = '<lead_id>';
```
Then re-run `/outreach pick` on a small batch including this lead.

### The agent picks the wrong segment
Manually fix and re-run:
```sql
UPDATE YOUR_TABLE SET lead_status = 'new'
WHERE id = '<lead_id>';
```

### The prompts feel off
Edit the relevant file under `prompts/`. Bump the `version:` frontmatter —
this is critical, because every future event will be tagged with the new
version, letting you compare reply rates between versions later.

### Two operators want to A/B test prompts
Two operators, two prompt versions: edit `outreach.md` to version
`outreach-v2`, but tell one operator to keep using `outreach-v1`. Both
versions get recorded on the event row. Compare reply rates by prompt
version after ~100 sends each.

## Default batch sizes

| Command | Default | Time per batch |
|---|---|---|
| `pick` | 5 | ~5–10 minutes (hook extraction + generation per lead) |
| `sync` | unlimited | seconds per lead |
| `followup` | 10 | ~5 minutes (no hook needed) |

## Analytics later

The events table is the source of truth for any analysis. Open a Jupyter
notebook or run plain SQL when you want answers like:

```sql
-- Reply rate by city
SELECT
  l."City",
  COUNT(*) FILTER (WHERE e.event_type='sent') AS sent,
  COUNT(*) FILTER (WHERE e.event_type='replied'
                   AND e.reply_classification='positive') AS pos,
  ROUND(100.0 *
    COUNT(*) FILTER (WHERE e.event_type='replied'
                     AND e.reply_classification='positive')::numeric
    / NULLIF(COUNT(*) FILTER (WHERE e.event_type='sent'), 0), 1) AS pct
FROM YOUR_EVENTS_TABLE e
JOIN YOUR_TABLE l ON l.id = e.lead_id
WHERE e.created_at > now() - interval '60 days'
GROUP BY l."City"
HAVING COUNT(*) FILTER (WHERE e.event_type='sent') >= 5
ORDER BY pct DESC NULLS LAST;
```

Don't add ML before you have ~100 sends. Plain cohort SQL gives 80% of the
value.
