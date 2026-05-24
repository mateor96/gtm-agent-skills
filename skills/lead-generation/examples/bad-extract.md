# Example: Bad Extract vs. Good Extract

The same candidate processed two ways. Use this to calibrate what `prompts/extract.md` should produce.

---

## The candidate

**Name:** Rosewood Coffee (from discover step)
**City:** Berlin
**Raw website from source:** `https://www.yelp.com/biz/rosewood-coffee-berlin`
**Instagram:** `https://www.instagram.com/rosewoodcoffee/`
**Overpass address:** `Rosenthaler Str. 44, 10178 Berlin`
**Source label:** `osm`

---

## Bad extract (what to avoid)

```json
{
  "name": "Rosewood Coffee GmbH",
  "city": "10178 Berlin",
  "address": "Rosenthaler Str.",
  "website": "https://www.yelp.com/biz/rosewood-coffee-berlin",
  "instagram": "https://www.instagram.com/rosewoodcoffee/",
  "email": "info@rosewoodcoffee.de",
  "phone": null,
  "venue_type": "artisan-coffee-and-tea-specialty",
  "source_label": "osm",
  "extract_confidence": 0.95
}
```

**Why this is bad:**

| Failure | Rule violated |
|---|---|
| `name` includes "GmbH" legal suffix | Strip GmbH, Ltd, UG, BV — these are not part of the brand |
| `city` includes postal code | City = city name only; postal code belongs in `address` |
| `address` is incomplete — no house number, no postal code | Store the full address as found, not a truncated version |
| `website` is a Yelp URL | Aggregator domains must be set to `null`, never stored as venue website |
| `instagram` is a full URL | Normalize to `@handle` format — strip `instagram.com/`, protocol, trailing `/` |
| `email` is inferred from domain | Never infer an email address — only write if explicitly found on a page |
| `venue_type` is a free-form invention | Must map to a canonical ICP category from `icp.md` |
| `extract_confidence: 0.95` despite multiple failures | Confidence should reflect actual data quality, not the agent's effort |

---

## Good extract (what to produce)

```json
{
  "name": "Rosewood Coffee",
  "city": "Berlin",
  "address": "Rosenthaler Str. 44, 10178 Berlin",
  "website": "https://rosewoodcoffee.de",
  "instagram": "@rosewoodcoffee",
  "email": null,
  "phone": null,
  "venue_type": "specialty_cafe",
  "source_label": "osm",
  "extract_confidence": 0.82
}
```

**Why this is correct:**

- `name`: legal suffix stripped, brand name confirmed by fetching homepage
- `city`: city name only — no postal code
- `address`: full address from OSM node as-is (house number + postal code present)
- `website`: the source had a Yelp URL, so the agent ran WebSearch `"Rosewood Coffee" Berlin` and found the real homepage. Yelp URL set to null, real domain stored instead
- `instagram`: normalized from `https://www.instagram.com/rosewoodcoffee/` → `@rosewoodcoffee`
- `email`: not found on homepage or contact page → `null` (not inferred)
- `venue_type`: maps to `specialty_cafe` from ICP categories in `icp.md`
- `extract_confidence: 0.82`: realistic — name + city + address confirmed from OSM, website confirmed from WebSearch, Instagram found; email and phone missing

---

## The five most common extraction failures

| Failure | Fix |
|---|---|
| Aggregator URL stored as `website` | Check domain against aggregator list; if match → `null`; run WebSearch to find real domain |
| Legal suffix in `name` (GmbH, Ltd, UG) | Strip before storing; keep only brand name |
| Postal code in `city` field | `city` = city name only; postal code belongs in `address` |
| Instagram stored as full URL | Always normalize to `@handle` |
| Email inferred from domain | Never write `info@<domain>` — only write if found explicitly on a contact page |
