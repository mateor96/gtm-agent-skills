# gtm-agent-skills

A collection of Claude Code skills for AI-powered B2B go-to-market operations.

Each skill is a self-contained agent definition: a `SKILL.md` that Claude Code loads as a slash command, a `runbook.md` for operating it, and prompt templates that encode your research and scoring logic.

## Skills

| Skill | Command | What it does | Status |
|---|---|---|---|
| [Lead Enrichment](./skills/lead-enrichment/) | `/enrich` | Researches leads, writes profiles, scores fit, extracts contacts | ✅ Production |
| [Lead Generation](./skills/lead-generation/) | `/generate` | Finds new prospects matching your ICP | 🚧 Planned |
| [Outreach](./skills/outreach/) | `/outreach` | Drafts personalized first-contact messages | 🚧 Planned |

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

1. Copy a skill folder into your project's `.claude/skills/` directory
2. **Global find-replace:** replace `[YOUR_PRODUCT]` with your product name and `YOUR_TABLE` with your table name across all files in the skill folder. These placeholders appear in `SKILL.md`, `prompts/profile.md`, `prompts/fit-score.md`, and `runbook.md`.
3. Edit `prompts/fit-score.md` — define what a score of 4 vs 1 looks like for your specific product
4. Set up your database MCP connection — see [docs/setup-mcp.md](./docs/setup-mcp.md)
5. Run `/enrich status` to verify the skill loads and counts your pending leads

## Design principles

- **Commit after every lead** — research one lead, write to DB, then move to the next. Never batch writes.
- **No hallucination** — if a fact can't be verified, it's omitted or flagged. Every profile reflects only what was found.
- **Parallelizable** — leads can be partitioned across multiple background agents for throughput. See [docs/parallel-agents.md](./docs/parallel-agents.md).
- **Auditable** — every run writes a JSONL log. Every write includes `updated_at = NOW()`.

## Adapting to your stack

The skills are written for Supabase + Claude Code MCP, but the patterns work with any database accessible via MCP or API. The `SKILL.md` files document which queries to adapt.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md).
