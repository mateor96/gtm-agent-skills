# /outreach — Outreach Skill

> 🚧 Planned. This skill is not yet implemented.

## What it will do

Draft and (optionally) send personalized first-contact messages to qualified leads, using the enriched Notes and Outreach Angle from the `/enrich` skill.

## Planned modes

```
/outreach draft --limit=10              # draft 10 messages for review
/outreach draft --fit-score=4           # only Fit Score 4 leads
/outreach draft --city=Hamburg          # filter by city
/outreach send --approved               # send messages marked approved
/outreach status                        # show draft/sent/replied counts
```

## Planned output columns

Written to the leads table:
- `Outreach Draft` — the drafted message text
- `Outreach Status` — draft / approved / sent / replied / not-interested
- `Outreach Channel` — email / instagram-dm / linkedin
- `Outreach Sent At` — timestamp
- `Outreach Notes` — reply summary or manual notes

## Draft quality principles

- **Lead with their language.** Use a phrase from their website or Instagram bio in the opening line.
- **Reference the Outreach Angle.** The `/enrich` skill wrote a tactical angle for every lead — use it.
- **One ask, one hook.** Don't pitch and ask for a meeting in the same message. Pick one.
- **Under 150 words.** First-contact messages that read in under 30 seconds get replied to.
- **No templates.** Every message must reference at least one specific detail from the lead's Notes.

## Planned channels

- **Email** — via Gmail MCP or SMTP
- **Instagram DM** — via browser automation (Playwright MCP)
- **LinkedIn** — via LinkedIn MCP (if available)

## Design notes

- Human approval step before any send (never auto-send without review)
- Sent messages logged to JSONL + written to DB
- Reply tracking via webhook or manual status update

## Contributing

If you implement this skill, follow the pattern from `../lead-enrichment/` and open a PR.
