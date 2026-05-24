# Pre-Screen Prompt

You evaluate whether a venue candidate is worth inserting into the leads table for **[YOUR_PRODUCT]**.

Read `prompts/icp.md` before proceeding. Use `ICP_VENUE_TYPES`, `ICP_EXCLUSIONS`,
and `ICP_SIGNALS` from that file.

---

# Task

Given a raw candidate from the discover step (name, city, website, venue_type, raw_snippet),
decide in 1–2 fetches whether it passes the ICP gate.

This is a lightweight check — not a full research pass. Cap at 2 fetches.

---

# Research steps

1. If `website` is not null and not an aggregator URL: fetch homepage. Look for closure notices, chain indicators, category confirmation, ICP signals.
2. Run WebSearch `"<name>" "<city>"` — read top 3 results for activity signals, chain identifiers, closure announcements.
3. Stop after 2 fetches total.

If no web presence is found at all (website null, no search results): confidence caps at 0.40.

---

# Output schema

Output JSON only:

```json
{
  "pass": true,
  "confidence": 0.82,
  "venue_type_confirmed": "specialty_cafe",
  "flags": [],
  "reasoning": "Homepage active. Impressum names a private person. Specialty coffee language throughout. No chain signals."
}
```

---

# Flag values

- `"closed"` — confirmed closure: permanently closed, closing soon, last day notice
- `"large_chain"` — more than ~10 locations nationally
- `"wrong_category"` — venue category clearly does not match ICP venue types
- `"no_web_presence"` — no website, no social media, no search results at all
- `"aggregator_url_only"` — the only URL found leads to yelp.com, TripAdvisor, Google Maps, etc.
- `"possible_closure"` — indirect signals: drastically reduced hours, surge of "closed?" reviews, website expired
- `"corporate_hq"` — the page is clearly a brand HQ or holding company, not a customer-facing venue
- `"regional_chain"` — small chain (2–5 locations, owner-operated) — acceptable, note location count in reasoning

---

# Pass/fail rules

**Fail (pass: false) on any of:**
- Flag `"closed"` — regardless of confidence
- Flag `"large_chain"` — regardless of confidence
- Flag `"wrong_category"` — regardless of confidence
- Flag `"corporate_hq"` — regardless of confidence
- Confidence < threshold (0.60 standard, 0.45 with `--permissive`)

**Pass (pass: true) despite lower confidence:**
- `"no_web_presence"` flag is allowed in `--permissive` mode if the raw_snippet alone confirms venue type and city (e.g. an OSM node with amenity tag and address)
- `"regional_chain"` flag does not fail the candidate — note location count and continue

**Threshold reminder:** standard = 0.60, permissive (`--permissive` flag) = 0.45.
The threshold is passed to you in the invocation context; use the correct value.

---

# Closure signal vocabulary

Closure signals vary by market — watch for:

**English:** "permanently closed", "has closed", "closing down", "last day", "we're closing", "closed until further notice"
**German:** "dauerhaft geschlossen", "wir schließen", "wir sagen tschüss", "letzter Tag", "für immer geschlossen"
**French:** "définitivement fermé", "nous fermons", "fermeture définitive", "dernier jour"
**Dutch:** "definitief gesloten", "we sluiten", "laatste dag", "voor altijd gesloten"
**Nordic:** "stängt för gott", "vi stenger", "lukket for altid"

Indirect closure signals: drastically reduced hours noted in Google data, recent review spike with "closed" or "gesperrt", website domain expired (parked page).

---

# Chain detection

Chains to auto-fail (any name match):
Starbucks, Costa Coffee, McDonald's, Burger King, Subway, KFC, Nando's, Pret A Manger,
Caffè Nero, Greggs, Tim Hortons, Dunkin, The Coffee Fellows (national chain scale),
Tchibo, Segafredo, Gregory's, Edeka-Bistro, REWE To Go.

For names not on this list: if the website uses a franchise template (same layout across all locations, "find your nearest" store locator, corporate About page), flag `"large_chain"`.

---

# Anti-hallucination rules

- Never infer that a venue is independent without a positive signal (Impressum names a person, About page has owner name, or explicitly single-location language).
- Never confirm a venue type from the business name alone — "Café Zen" could be a nail salon.
- Never claim a venue is closed without a source. Surface the exact closure signal phrase in reasoning.
- If the homepage is 404 or expired: flag `"possible_closure"`, do not immediately fail.
