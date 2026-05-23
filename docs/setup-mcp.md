# MCP Setup for gtm-agent-skills

The enrichment skill requires two MCP-connected tools in Claude Code:
1. **Database MCP** — to read and write leads (examples use Supabase)
2. **Web tools** — WebFetch and WebSearch (built into Claude Code)

---

## Setting up Supabase MCP

### 1. Install the Supabase MCP server

```bash
npx @supabase/mcp-server-supabase@latest init
```

Or follow the official guide: https://supabase.com/docs/guides/getting-started/mcp

### 2. Configure in Claude Code

Add to your project's `.claude/mcp.json` (or global `~/.claude/mcp.json`):

```json
{
  "mcpServers": {
    "supabase": {
      "command": "npx",
      "args": ["-y", "@supabase/mcp-server-supabase@latest"],
      "env": {
        "SUPABASE_ACCESS_TOKEN": "your-personal-access-token"
      }
    }
  }
}
```

Get your personal access token at: https://app.supabase.com/account/tokens

### 3. Verify the connection

In Claude Code, run:
```
/enrich status
```

If the MCP is connected, it will execute the queries in `pending.sql` against your project.

---

## Tool names used in the skill

The SKILL.md references these MCP tool names. If your MCP server uses different names, update SKILL.md accordingly.

| Tool | Used for |
|---|---|
| `mcp__execute_sql` | All Supabase DB reads and writes |
| `WebFetch` | Fetching venue websites |
| `WebSearch` | Searching for venue info and reviews |

The exact tool name prefix depends on your MCP server name. For Supabase's official MCP server, the tool is `mcp__claude_ai_Supabase__execute_sql`. For a custom setup it may differ — check with `/mcp` in Claude Code to list available tools.

---

## Using a different database

The skill works with any database accessible via MCP. Adapt these parts:

- **SKILL.md** — replace `execute_sql` tool calls with your DB's MCP tool
- **pending.sql** — rewrite for your SQL dialect (MySQL, SQLite, etc.)
- **schema.sql** — adapt CREATE TABLE syntax
- **partition.py** — replace the Supabase REST API calls with your DB's API/SDK

For local databases, you can also use a file-based approach: export leads to JSON, run `partition.py --input-file leads.json`, and write back via your DB client.

---

## Enabling WebFetch and WebSearch

These are built-in Claude Code tools, enabled by default. If they're not available:

1. Check your Claude Code plan — web tools require an active subscription
2. In Claude Code settings, verify "Web search" is enabled
3. Some enterprise configurations disable web tools — check with your admin

---

## Minimal setup without MCP

If you don't have MCP configured, you can still use the prompts manually:

1. Export leads from your DB as JSON
2. Run Claude Code with the prompt files as context
3. Paste the SQL outputs back into your DB

This is slower but useful for testing prompt quality before full automation.
