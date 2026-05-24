# Example: Sample /generate Session

This is an annotated dry-run transcript for Berlin specialty cafés.
Shows the full pipeline: discover → pre-screen → extract → dedup → insert report.

---

## Command

```
/generate --city=Berlin --category=specialty-cafe --limit=5 --dry-run
```

---

## Step 1–2: Load ICP, run status

Agent reads `prompts/icp.md`. Confirms product: "Satsuki Matcha". ICP primary categories include `specialty_cafe`. No unfilled placeholders found.

Status query result:
```
total_leads: 847   generated_today: 0   awaiting_enrichment: 12   stale_unenriched: 0
```

---

## Step 3: Build city dedup snapshot

```sql
SELECT id, lower(trim("Name")) AS name_norm, "City", "Website",
       lower(trim(regexp_replace(coalesce("Website",''), '^https?://(www\.)?|/$', '', 'gi'))) AS url_norm
FROM public.leads WHERE "City" ILIKE '%Berlin%';
```
→ 94 existing Berlin rows loaded into memory.

---

## Step 4: Discover candidates (target: 15 raw for limit=5)

**WebSearch query:** `specialty coffee matcha Berlin`
→ 6 candidates extracted from snippets

**WebSearch query:** `Bio Café Tee Berlin`
→ 5 candidates extracted

**Overpass API (Berlin, amenity=cafe):**
→ 12 nodes with name tags returned (4 already in WebSearch results, deduped at collection)
→ Net new: 8 Overpass candidates

**Total raw candidates: 19**

---

## Step 5: Pre-screen (19 candidates → 12 pass)

| Candidate | Result | Flags | Confidence |
|---|---|---|---|
| Café Blume, Prenzlauer Berg | pass | — | 0.88 |
| Rosewood Coffee, Mitte | pass | — | 0.83 |
| **Starbucks Friedrichstraße** | **FAIL** | large_chain | 0.97 |
| Matchastube Berlin | pass | — | 0.91 |
| Berliner Kaffeeroesteri | pass | — | 0.79 |
| Café Polar, Neukölln | pass | — | 0.72 |
| **Hotel Adlon Bistro** | **FAIL** | corporate_hq | 0.85 |
| Tea House Mitte | pass | — | 0.68 |
| **Fitch & Co.** | **FAIL** | wrong_category (clothing boutique) | 0.82 |
| Lotus Wellness & Tee | pass | regional_chain (2 locations) | 0.74 |
| Brunchery Kreuzberg | pass | — | 0.65 |
| Grüntöne Café | pass | — | 0.77 |
| Kaffeebar Zehlendorf | pass | — | 0.61 |
| **Mr. Baker GmbH** | **FAIL** | wrong_category (bakery chain) | 0.71 |
| Aesop Concept Store | pass | — | 0.63 |
| Teestube Charlottenburg | pass | — | 0.82 |
| **Studio K** | **FAIL** | wrong_category (cinema) | 0.88 |
| Neukölln Collective | pass | — | 0.69 |
| Bonvivant Crêperie | pass | — | 0.64 |

**12 pass, 7 discarded** (3× large_chain/corporate, 3× wrong_category, 1× other)

---

## Step 6: Extract structured data (12 candidates)

Sample extracted records:

```json
{"name":"Café Blume","city":"Berlin","address":"Kastanienallee 22, 10435 Berlin",
 "website":"https://cafeblume.de","instagram":"@cafeblume_berlin","email":null,
 "phone":null,"venue_type":"specialty_cafe","source_label":"web","extract_confidence":0.91}

{"name":"Rosewood Coffee","city":"Berlin","address":"Rosenthaler Str. 44, 10178 Berlin",
 "website":"https://rosewoodcoffee.de","instagram":"@rosewoodcoffee","email":"hi@rosewoodcoffee.de",
 "phone":null,"venue_type":"specialty_cafe","source_label":"osm","extract_confidence":0.87}

{"name":"Matchastube","city":"Berlin","address":null,
 "website":"https://matchastube.de","instagram":"@matchastube","email":null,
 "phone":null,"venue_type":"matcha_cafe","source_label":"web","extract_confidence":0.73}
```

One extraction failed (aggregator URL only, no direct website found):
```json
{"action":"extract_failed","name":"Bonvivant Crêperie","reason":"aggregator_url","source":"web"}
```

**11 records extracted, 1 extract_failed**

---

## Step 7: Deduplicate (11 candidates vs 94 existing Berlin rows)

| Candidate | Dedup result |
|---|---|
| Café Blume | url_norm match found → **duplicate** (already in DB) |
| Rosewood Coffee | no match → accept |
| Matchastube | no match → accept |
| Berliner Kaffeeroesteri | url_norm match → **duplicate** |
| Café Polar | no match → accept |
| Tea House Mitte | fuzzy name match "TeaHouse Mitte" → disambiguation search → same venue → **duplicate** |
| Lotus Wellness & Tee | no match → accept |
| Brunchery Kreuzberg | no match → accept |
| Grüntöne Café | no match → accept |
| Teestube Charlottenburg | no match → accept |
| Neukölln Collective | no match → accept |

**3 duplicates, 8 new**

Since `--limit=5`, only the first 5 of the 8 new leads would be inserted.

---

## Step 8–9: Dry-run — planned inserts (not executed)

```
[DRY RUN] Would insert 5 leads:
  1. Rosewood Coffee     — specialty_cafe — source: osm  — confidence: 0.87
  2. Matchastube         — matcha_cafe    — source: web  — confidence: 0.73
  3. Café Polar          — specialty_cafe — source: osm  — confidence: 0.72
  4. Lotus Wellness & Tee — wellness_studio — source: web — confidence: 0.74
  5. Brunchery Kreuzberg — specialty_cafe — source: web  — confidence: 0.65

[DRY RUN] No DB writes. No lock file created. No log written.
```

---

## Step 12: Report

```
Discovery:    19 candidates found (web: 11, osm: 8)
Pre-screen:   7 discarded (3 large_chain/corporate, 3 wrong_category, 1 confidence)
Extraction:   1 failed (aggregator URL only)
Dedup:        3 duplicates skipped
Would insert: 5 new leads (limit reached)

Next step: remove --dry-run to execute inserts, then:
  /enrich profile --segment=Berlin --limit=5
```

---

## Notes on this example

- Starbucks correctly caught by chain detection (known chain list)
- "Fitch & Co." shows why website fetch matters — name alone doesn't reveal category
- "Tea House Mitte" shows fuzzy dedup in action (typo variant caught)
- "Café Blume" was already in DB — URL match caught it without LLM call
- `extract_confidence: 0.65` (Brunchery Kreuzberg) is accepted in standard mode (above 0.60 threshold)
