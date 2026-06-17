# /outreach — Outreach Agent Skill

Draft, send, sync, and follow up on personalized B2B first-contact emails
to qualified leads — driven by the enriched `Notes` and `Fit Score` that
the `/enrich` skill wrote. Everything happens from one Claude Code session
using your database MCP + the Gmail MCP.

## What it does

- Picks eligible leads (high `Fit Score`, substantive `Notes`, has email,
  never contacted) from your leads table
- Extracts a personalization hook from each lead's `Notes`, then generates
  a first-touch email — one ask, one hook, under ~200 words
- Creates the email as a Gmail **draft** (never auto-sends — a human
  reviews and hits Send)
- Runs programmatic guards before drafting: subject/body length,
  personalization present, no forbidden boilerplate phrases
- Syncs Gmail back to the database: detects sent messages, classifies
  inbound replies (positive / negative / oof / bounce / other), flags
  bounces, marks dead leads dormant
- Drafts 7-day follow-ups for non-responders, max twice, in the same
  thread
- Logs every action to an append-only events table — the source of truth
  for reply-rate analytics

## Argument grammar

```
/outreach status                            # pipeline counts
/outreach pick --segment=cafe --limit=10    # draft 10 cafés in Gmail
/outreach pick --city=Munich --limit=5      # filter by city
/outreach sync                              # detect sends, replies, bounces
/outreach followup --limit=10               # draft 7-day nudges
/outreach pipeline                          # full pipeline + reply rate
/outreach --dry-run                         # plan, no writes
```

## State machine

A lead moves through `lead_status` values:

```
new → drafted → contacted → followup_drafted → contacted → … → dormant
                     │
                     └→ replied (positive / negative / oof / other)
                     └→ bounced
```

| value | meaning |
|---|---|
| `new` | never touched by outreach |
| `drafted` | Gmail draft exists, awaiting human review + send |
| `contacted` | email actually sent (detected by sync) |
| `followup_drafted` | followup draft exists, awaiting send |
| `replied` | inbound reply received (drill into events for classification) |
| `bounced` | delivery failure |
| `dormant` | 2 followups + 7 days silence, recheck in 90 days |

## Data model

- **Leads table** (default `public.leads`) — current lead state. Outreach
  adds the columns: `first_contacted_at`, `last_contacted_at`,
  `last_reply_at`, `outreach_gmail_thread_id`, `followup_count`,
  `do_not_contact`. `lead_status` carries the values above.
- **Events table** (default `public.outreach_events`) — append-only log of
  every action (`drafted`, `sent`, `replied`, `bounced`, `guard_rejected`,
  `followup_drafted`). One row per action. Source of truth for analytics.
  Each row records the `prompt_version`, `operator`, `fit_at_send`, and
  `segment_at_send` so you can compare reply rates across prompt versions
  and cohorts later.

## Files

```
skills/outreach/
  SKILL.md             # the skill Claude Code loads on /outreach
  runbook.md           # operating manual
  eligible.sql         # canonical eligibility query
  prompts/
    _voice.md          # voice, forbidden words, signature (worked example, German)
    _about.md          # product-facts config template (fill this in)
    outreach.md        # first-touch generation prompt (worked example, German)
    hook-extract.md    # personalization hook extractor (worked example, German)
    followup-1.md      # 7-day nudge (worked example, German)
    followup-2.md      # final touch (worked example, German)
    reply-classify.md  # reply classifier (Haiku-friendly)
  logs/                # per-run JSONL logs (gitignored, created on first run)
  .locks/              # session lock files (gitignored, created on first run)
```

## A note on the German prompts

`_voice.md`, `outreach.md`, `hook-extract.md`, `followup-1.md`, and
`followup-2.md` are a **worked example of German-language B2B cold-email
craft** — the core value of this skill. They encode a specific, opinionated
voice (concrete, no marketing register, "we" never "I", a strict
forbidden-phrase list, a fixed four-paragraph mail structure). They are
kept in German on purpose; that craft is the point. **Adapt them to your
own language, brand, and voice** before running. `SKILL.md`, `runbook.md`,
`eligible.sql`, and `reply-classify.md` are language-neutral instructions.

## Setup

1. Copy this folder into `.claude/skills/outreach/`
2. **Global find-replace:** `YOUR_TABLE`, `YOUR_EVENTS_TABLE`,
   `YOUR_DB_PROJECT_ID`
3. Fill in the PII placeholders: `[YOUR_PRODUCT]`, `[YOUR_OUTREACH_INBOX]`,
   `[YOUR_DOMAIN]`, `[YOUR_PHONE]`, `[YOUR_CONTACT_EMAIL]`, and the operator
   names (`[OPERATOR_A]` / `[OPERATOR_B]`)
4. Fill in `prompts/_about.md` — your product facts (the only file the
   generation prompts may treat as ground truth)
5. Rewrite the German prompts (`_voice.md`, `outreach.md`,
   `hook-extract.md`, `followup-*.md`) into your own language and voice
6. Add the outreach columns to your leads table and create the events
   table (see **Data model** above)
7. Connect the Gmail MCP to `[YOUR_OUTREACH_INBOX]`
8. `export OUTREACH_OPERATOR=[OPERATOR_A]`
9. Run `/outreach status` to verify the connection
10. Run `/outreach pick --limit=2 --dry-run` for a preview

Full setup guide: `runbook.md`

## Design notes

- **Never auto-sends.** Every email is created as a Gmail draft for human
  review. The human hits Send; `/outreach sync` detects it afterward.
- **Hook before pitch.** Every first-touch leads with a specific,
  acknowledging observation about the venue, generated from its `Notes` —
  no templates, no generic praise.
- **Guards before drafting.** Programmatic checks (length, personalization,
  forbidden phrases, language match) reject weak drafts before they reach
  Gmail; rejections are logged for review.
- **Prompt versioning is load-bearing.** Every prompt file carries a
  `version:` and every event records it, so reply rates can be compared
  across prompt iterations.
- **Works alongside /enrich.** Enrich first (writes `Notes`, `Fit Score`,
  `Contact Person`), then outreach. The two skills share the same table and
  never collide on locks.

## Prompt versions

Every prompt file has YAML frontmatter with a `version:` key. The skill
records this version on every event row, so you can compare reply rates
across versions later. Bump the version whenever a prompt file changes.
