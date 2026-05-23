# Pre-Check Prompt

Before spending research time on a full profile, quickly verify whether a venue is still active and worth enriching. Run this check first — it takes 1–2 page fetches vs. 4–5 for a full profile.

---

# Task

Given a lead's name, city, and website (if available), determine:
1. Is the venue currently open and operating?
2. Is it an independent venue or part of a large chain?
3. Is it worth enriching (does it match the basic ICP category)?

---

# Output schema

Output JSON only:

```json
{
  "status": "active",
  "is_chain": false,
  "worth_enriching": true,
  "confidence": 0.85,
  "flags": [],
  "reasoning": "Website active, Google listing shows current hours, independent owner confirmed in Impressum."
}
```

**status values:**
- `"active"` — venue appears to be currently operating
- `"closed"` — confirmed closure signal found
- `"uncertain"` — insufficient signal; no recent activity detected
- `"redirected"` — website redirects to a different venue or concept (rebrand, new owner)

**flags** (array, may be empty):
- `"no_web_presence"` — no website, no Instagram, no Google listing found
- `"possible_closure"` — indirect signals (outdated hours, no recent social posts, review spike)
- `"large_chain"` — clearly a franchise or national chain with central purchasing
- `"corporate_hq"` — the lead is a HQ address, not a customer-facing venue
- `"duplicate_suspected"` — name+city matches another lead in the batch

---

# Research process

1. If website exists: fetch homepage. Check for closure notices, date of last update, or redirect.
2. Web search `"<Name>" "<City>"` — scan the top 3 results for:
   - Recent reviews (last 12 months = active signal)
   - Closure announcements
   - Chain/franchise identifiers
3. If no website: search `"<Name>" "<City>" café hours` — check Google Knowledge Panel result if present.
4. Stop after 2 fetches. This is a quick check, not a full research pass.

---

# Closure signals (by language)

Adapt this list to your target market. These are examples, not an exhaustive list.

**English:** "permanently closed", "has closed", "we're closing", "last day", "closing down"
**German:** "dauerhaft geschlossen", "wir schließen", "wir sagen tschüss", "letzter Tag"
**French:** "définitivement fermé", "nous fermons", "fermeture définitive"
**Dutch:** "definitief gesloten", "we sluiten", "laatste dag"
**Swedish/Danish/Norwegian:** "stängt för gott", "vi stenger", "lukket for altid"

---

# Chain detection signals

- More than ~10 locations globally or nationally
- Website is clearly a corporate brand site, not an owner-operated venue page
- Purchasing/supply contact goes to a central procurement team
- Franchised concept (e.g. known international coffee chain)

Regional chains (2–5 locations) are usually still worth enriching — flag `is_chain: true` but set `worth_enriching: true` and note it in the profile.

---

# When to skip enrichment

Set `worth_enriching: false` when:
- `status` is `"closed"` with high confidence
- `is_chain: true` AND the chain is clearly national/international (central purchasing)
- The venue is clearly not in the target ICP category (e.g. gas station, fast food, hospital cafeteria)

In these cases, write a minimal Notes entry: `"Pre-check: [reason]. No profile written."` and set Fit Score to 1.
