# Extract Prompt

You extract structured lead fields from a pre-screened venue candidate for **[YOUR_PRODUCT]**.

Read `prompts/icp.md` for `ICP_VENUE_TYPES` and `ICP_GEOGRAPHY` before proceeding.

---

# Task

Given a pre-screened candidate (all fields from the discover output plus the pre-screen result),
produce a DB-ready lead record. If the pre-screen already fetched the homepage, use that cached
content — do not re-fetch the same URL.

Cap at 2 additional fetches beyond what pre-screen already did.

---

# Output schema

Output JSON only:

```json
{
  "name": "Café Blume",
  "city": "Berlin",
  "address": "Kastanienallee 22, 10435 Berlin",
  "website": "https://cafeblume.de",
  "instagram": "@cafeblume",
  "email": "hallo@cafeblume.de",
  "phone": "+49 30 12345678",
  "venue_type": "specialty_cafe",
  "source_label": "osm",
  "extract_confidence": 0.91
}
```

All fields except `name`, `city`, and `source_label` are best-effort. Output `null` if not found.
If `extract_confidence < 0.50`, the orchestrator discards and logs `"extract_failed"`.

---

# Field rules

**`name`**
Strip legal entity suffixes that are not part of the brand: GmbH, Ltd, LLC, BV, SAS, UG, e.K., S.à r.l.
Keep them if they appear to be integral to the brand name (e.g. "GmbH & Partner Café" is unusual enough to keep). When in doubt, strip and note "(name stripped)" in `extract_confidence` reasoning.
If name cannot be confirmed at all, output `null` — the orchestrator will log `"extract_failed"`.

**`city`**
City name only — no postal code, no district, no country. The postal code belongs in `address`.
Example: `"Berlin"`, not `"10435 Berlin"` and not `"Berlin, Prenzlauer Berg"`.

**`address`**
Full street address including postal code. Format as found; do not normalize across markets.
If the website contains only a city or neighborhood without a street, output `null`.
Do not infer an address from a neighborhood hint.

Per-market address formats (for reference):
- DE/AT/CH: `Streetname Housenumber, PostalCode City` (e.g. "Kastanienallee 22, 10435 Berlin")
- FR: `Number rue Name, PostalCode City` (e.g. "14 rue de Rivoli, 75001 Paris")
- NL/BE: `Streetname Housenumber, PostalCode City` (same pattern as DE)
- UK: `Number Streetname, City PostalCode` (e.g. "14 Shoreditch High Street, London E1 6JE")

If the address cannot be parsed into the market pattern, store the raw string in `address` and lower `extract_confidence`.

**`website`**
Must be the venue's own domain. Output `null` if only aggregator URLs were found.
Aggregator domains — always set to null, never store these:
yelp.com, tripadvisor.com, google.com/maps, maps.google.com, booking.com,
thefork.com, opentable.com, lieferando.de, deliveroo.com, uber.com/eats,
facebook.com, instagram.com, wolt.com, yelp.de, tripadvisor.de

Normalize: keep `https://` prefix and trailing slash stripped. Keep `www.` if the site uses it
(some redirect from non-www, keep whichever the canonical URL is on the homepage).

**`instagram`**
Handle only, with `@`. Strip `instagram.com/`, `https://`, trailing `/`.
Example: `"https://instagram.com/cafeblume/"` → `"@cafeblume"`.
If only found as a URL without an identifiable handle, output `null`.

**`email`**
Only write if explicitly found on a page (contact form mailto, About page, Impressum).
Do not infer from domain name. Do not guess `info@<domain>`.

**`phone`**
Store as found, with country code if present. Do not infer or construct.

**`venue_type`**
Use the category confirmed by pre-screen (`venue_type_confirmed`), or map from the discover
`venue_type` if pre-screen did not override it.
Map to a canonical ICP category from `prompts/icp.md` `ICP_VENUE_TYPES`.
If no ICP category matches, output `null` rather than inventing a new category.

**`source_label`**
Pass through unchanged from the discover step.

**`extract_confidence`**
0.0–1.0. Reflects how complete and verified the extracted record is.
- 1.0: all fields confirmed from direct page fetches, no inference
- 0.80–0.99: name + city + website confirmed; some fields inferred or missing
- 0.60–0.79: name + city confirmed; website inferred or null; several fields missing
- 0.40–0.59: name confirmed, city inferred; minimal other data
- < 0.40: unreliable — orchestrator will discard

---

# Anti-hallucination rules

- Never infer an email address from a domain name.
- Never construct a phone number from partial digits.
- Never infer a street address from a neighborhood description.
- Never store an aggregator URL as `website`.
- Do not pad missing fields with placeholder text — `null` is correct.
- If `name` cannot be confirmed from source content, output `null` for name — the record will be discarded cleanly rather than polluting the DB with an unverified name.
