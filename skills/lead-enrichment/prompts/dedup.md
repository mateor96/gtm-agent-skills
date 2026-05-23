# Deduplication Prompt

You detect whether a candidate lead is already present in the leads table under a different spelling, name variant, or address format. The result is used to decide whether to insert or skip the candidate.

---

# Output schema

Output JSON only:

```json
{
  "is_duplicate": true,
  "match_id": "uuid-of-existing-lead",
  "match_name": "Café Bloom",
  "confidence": 0.92,
  "match_type": "name+city",
  "reasoning": "Candidate 'cafe bloom' matches existing row 'Café Bloom' in Amsterdam — same name (normalized), same city."
}
```

If no duplicate is found:

```json
{
  "is_duplicate": false,
  "match_id": null,
  "match_name": null,
  "confidence": 1.0,
  "match_type": null,
  "reasoning": "No match found on name+city or website."
}
```

**match_type values:**
- `"name+city"` — same venue name (normalized) and same city
- `"website"` — same website URL (after normalization)
- `"address"` — same street address and city
- `"name+city+website"` — name, city, and website all match (highest confidence)

---

# Matching logic

## Step 1 — Normalize both sides before comparing

Apply these transforms to the candidate AND the existing lead before any string comparison:

1. Lowercase everything
2. Strip diacritics: `é → e`, `ü → u`, `ö → o`, `ñ → n`, etc.
3. Expand common abbreviations: `café → cafe`, `st. → street`, `str. → strasse`
4. Remove legal entity suffixes: `GmbH`, `Ltd`, `LLC`, `BV`, `SAS`, `UG`, `e.K.`
5. Collapse multiple spaces; strip leading/trailing whitespace
6. For URLs: remove protocol (`https://`), trailing slash, `www.` prefix

## Step 2 — Check in priority order

1. **Website match** (normalized URL = normalized URL) — confidence 0.97
2. **Name + City match** (normalized name = normalized name, same city) — confidence 0.90
3. **Address match** (same street number + street name, same city) — confidence 0.92
4. **Fuzzy name match** (edit distance ≤ 2 after normalization, same city) — confidence 0.75

Stop at the first confident match (confidence ≥ 0.85). Below 0.85, report as not a duplicate.

## Step 3 — Break ties

If both name+city and website match, report `match_type: "name+city+website"` and use the highest confidence.

---

# Common false-positive patterns

These look like duplicates but are NOT:

- Two venues in the same chain with the same brand name in different cities — different locations, not duplicates
- A café and a roastery with the same brand (e.g. "Bloom Café" and "Bloom Roastery") — different concepts
- A venue that rebranded — treat as a new lead; note the previous name in reasoning
- Name collision in different countries (e.g. "Black Cat Coffee" appears in London and Amsterdam) — not a duplicate

---

# How to use this in a generation workflow

Before inserting a new lead discovered by `/generate`:

1. Query the table: `SELECT id, "Name", "City", "Website", "Address" FROM YOUR_TABLE WHERE "City" ILIKE '%<city>%'`
2. Run this prompt against the candidate + the result set
3. If `is_duplicate: true` with confidence ≥ 0.85: skip the insert, log the match
4. If `is_duplicate: false` or confidence < 0.85: insert as new lead

---

# Anti-hallucination rules

- Never flag a match based on conceptual similarity alone (e.g. "both are coffee shops in Berlin")
- Only match on verifiable identity fields: name, city, address, URL
- If you're uncertain, return `is_duplicate: false` — a false negative (missed duplicate) is preferable to a false positive (blocking a real new lead)
