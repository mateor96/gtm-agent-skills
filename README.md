# gtm-agent-skills

A collection of Claude Code skills for AI-powered B2B go-to-market operations.

Each skill is a self-contained agent definition: a `SKILL.md` that Claude Code loads as a slash command, a `runbook.md` for operating it, and prompt templates that encode your research and scoring logic.

> **Origin:** this framework was extracted from a real implementation built for a premium Japanese matcha brand doing wholesale outreach across Europe. The lead enrichment skill has been running in production against a table of 10,000+ café and restaurant leads. It's been generalized here so it works for any product sold B2B to physical venue businesses.

## Skills

| Skill | Command | What it does | Status |
|---|---|---|---|
| [Lead Enrichment](./skills/lead-enrichment/) | `/enrich` | Researches leads, writes profiles, scores fit, extracts contacts | ✅ Production |
| [Lead Generation](./skills/lead-generation/) | `/generate` | Discovers venues matching your ICP and writes raw leads to your table | ✅ Available |
| [Outreach](./skills/outreach/) | `/outreach` | Drafts personalized first-contact emails, syncs replies, schedules followups | ✅ Available |

## Who this is for

These skills are designed for **physical venue businesses** with a public web presence: cafés, restaurants, bars, studios, gyms, shops, hotels, wellness and beauty spaces. If you sell a B2B product to that kind of venue — food or beverage ingredients, equipment, hospitality software, retail products — the enrichment skill works with minimal adaptation.

**What it handles well:**
- Any venue with a website, Instagram, or legal disclosure page
- European markets: DE/AT/CH (Impressum), FR (Mentions légales), NL/BE (Colofon), UK, Nordics
- US and other markets via About/Team page and web search fallbacks
- Small independents and owner-operated groups (2–10 locations)

**Where it breaks down:**
- **Pure B2B / SaaS targets** — the research pattern assumes a consumer-facing venue. A software company or logistics firm has no Impressum with an owner name and no Instagram vibe to read.
- **Large enterprises** — the contact-person prompt looks for founders and owners on About pages. Enterprise procurement runs through a team, not a single named decision-maker.
- **LinkedIn-first industries** — professional services, consulting, tech. The skill has no LinkedIn research step.
- **US-heavy prospecting without a web presence** — contact extraction relies on legal disclosure pages that don't exist in the US; accuracy drops to About/Team page fallbacks only.

For B2B SaaS targets or enterprise outreach, the profile structure and scoring logic are reusable but the research process and contact-person prompt would need significant rework.

## How it works

Skills are loaded by Claude Code from `.claude/skills/<name>/SKILL.md`. When you type `/enrich` in Claude Code, it reads that file and executes the defined workflow using your MCP-connected tools (database, web search, browser).

```
/enrich                    # auto-pick next task
/enrich profile --limit=3  # enrich 3 leads with full profiles
/enrich status             # show pending counts
```

## Prerequisites

- [Claude Code](https://claude.ai/code) with an active session
- A CRM or database accessible via MCP (examples use Supabase)
- Web search + WebFetch tools enabled

## Setup

1. Copy the skill folders you need into your project's `.claude/skills/` directory
2. **Global find-replace:** replace `YOUR_PRODUCT`, `YOUR_TABLE`, and `YOUR_DB_PROJECT_ID` across all files in the skill folders
3. **For `/generate`:** fill in `prompts/icp.md` — your product, venue categories, target markets, and search queries. Run `scripts/source-column.sql` to add the `"Source"` column to your table.
4. **For `/enrich`:** edit `prompts/fit-score.md` — define what a score of 4 vs 1 looks like for your product
5. Set up your database MCP connection — see [docs/setup-mcp.md](./docs/setup-mcp.md)
6. Run `/generate status` and `/enrich status` to verify both skills load and connect to your DB

## Design principles

- **Commit after every lead** — research one lead, write to DB, then move to the next. Never batch writes.
- **No hallucination** — if a fact can't be verified, it's omitted or flagged. Every profile reflects only what was found.
- **Parallelizable** — leads can be partitioned across multiple background agents for throughput. See [docs/parallel-agents.md](./docs/parallel-agents.md).
- **Auditable** — every run writes a JSONL log. Every write includes `updated_at = NOW()`.

## Adapting to your stack

The skills are written for Supabase + Claude Code MCP, but the patterns work with any database accessible via MCP or API. The `SKILL.md` files document which queries to adapt.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md).
