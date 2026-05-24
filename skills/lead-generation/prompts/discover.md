# Discovery Prompt

You discover B2B venue prospects for **[YOUR_PRODUCT]** in a target city.

Read `prompts/icp.md` before proceeding. Use `ICP_VENUE_TYPES`, `ICP_SEARCH_QUERIES`,
and `ICP_EDITORIAL_SOURCES` from that file.

---

# Task

Given: `city`, `category` (one ICP category or "all primary"), `limit`, `source` tier override (optional).

Produce a raw candidate list — a JSON array of venue candidates — containing 3× `limit` entries
(to account for pre-screen and dedup losses). Each candidate is unvalidated raw data from the source.

---

# Source tiers

Work through tiers in order. Stop when the raw candidate list reaches 3× `limit`.

## Tier 1 — preferred (no API key required)

### 1a. WebSearch with ICP query templates

Use the `ICP_SEARCH_QUERIES` templates from `icp.md`, substituting `{city}` with the target city.
Select 2–4 language-appropriate templates for the target market (see `ICP_GEOGRAPHY`).

Run each query with WebSearch. From each result set, extract:
- Business name
- City (verify it matches the target, not a same-name city in another country)
- Website URL (only if it is the venue's own domain — not yelp.com, tripadvisor.com, google.com/maps, or other aggregators)
- Short snippet text (for pre-screen context)

Discard any result where the URL is an aggregator domain. Set `website: null` if no direct venue URL is found.

### 1b. OpenStreetMap Overpass API

Use WebFetch to query the Overpass API. Only use this source if `ICP_GEOGRAPHY` rates the target
market as HIGH or MEDIUM for Overpass coverage.

Endpoint: `https://overpass-api.de/api/interpreter`

**Two query modes — use the appropriate one:**

**City-name mode** (default, when `--tile` is not active):
```
[out:json][timeout:25];
area["name"="<city>"]["admin_level"~"6|8"]->.a;
(
  node["amenity"="cafe"]["name"](area.a);
  way["amenity"="cafe"]["name"](area.a);
);
out body;
```

**Tile/bbox mode** (when `--tile` is active — always use this form):
```
[out:json][timeout:25];
(
  node["amenity"="cafe"]["name"](<bbox_south>,<bbox_west>,<bbox_north>,<bbox_east>);
  way["amenity"="cafe"]["name"](<bbox_south>,<bbox_west>,<bbox_north>,<bbox_east>);
);
out body;
```
Replace `<bbox_*>` with the tile's exact coordinates from `tile_coverage`. The bbox query is
geographically precise and never misidentifies city-name collisions (e.g. Berlin, NJ vs Berlin, DE).

OSM amenity tag map — adapt category names to match your `ICP_VENUE_TYPES` in `icp.md`:
| ICP category (examples — replace with yours) | OSM tag |
|---|---|
| café-type categories (specialty_cafe, tea_room, health_food_cafe, etc.) | `amenity=cafe` |
| restaurant-type categories (organic_restaurant, etc.) | `amenity=restaurant` |
| wellness/fitness categories (yoga_studio_with_cafe, wellness_studio, etc.) | `leisure=fitness_centre` or `amenity=spa` |
| deli / fine-food shop categories | `shop=deli` or `shop=cheese` |
| concept store categories | `shop=gift` (combine with `name` filter) |

Extract from each OSM node: `id` (node ID), `name` tag, `addr:street` + `addr:housenumber` +
`addr:postcode` for address, `website` tag if present (many nodes lack this — that is expected).
Always capture `id` — it is stored as `"OSM ID"` and enables exact dedup on subsequent runs.

**Rate limit:** Maximum one Overpass query per run. Wait 3 seconds before any follow-up Overpass call.

**Overpass error handling:**
- HTTP 429: wait 10 seconds, retry once on `overpass.kumi.systems/api/interpreter` (same query). If still 429: skip, log `"overpass_skipped"`, continue to editorial.
- HTTP 504: retry immediately on `overpass.kumi.systems/api/interpreter`. If still 504: skip, log `"overpass_skipped"`, continue to editorial.
- Empty result (0 elements, no HTTP error): genuine empty area — do not retry. Log `"tile_empty"` and proceed (0 candidates from OSM).

In tile mode, there is no editorial fallback. If both primary and mirror 504: mark tile `failed` (not `done`) and abort the run.

### 1c. Editorial guides

Fetch list pages from `ICP_EDITORIAL_SOURCES` in `icp.md` for the target market.
Use WebFetch on each URL. Extract venue names and website links from the HTML content.

Fetch at most 2 editorial URLs per run. If a page is paginated, fetch page 1 only.
Mark extracted leads with `source_label: "editorial"`.

---

## Tier 2 — fallback (use only if Tier 1 yields < 2× limit)

### 2a. Yelp snippets (WebSearch only, never WebFetch)

Run: `site:yelp.com "<city>" "<category>"` via WebSearch.
Extract business names and address snippets from the result snippets only.
Do NOT fetch any yelp.com page — cookie walls block content.
Set `website: null` for all Yelp-sourced candidates.
Maximum 2 WebSearch calls for this source per run.

### 2b. TripAdvisor snippets (WebSearch only, never WebFetch)

Same pattern as Yelp. `site:tripadvisor.com "<city>" "<category>"`.
Maximum 2 WebSearch calls.

---

## Excluded sources

Do not use these in any form:
- Google Maps Places API — requires billing key
- Instagram location or hashtag pages — JS-rendered, no data
- LinkedIn — not indexed for venue discovery
- Any direct Yelp or TripAdvisor page fetch

---

# Output schema

Output a JSON array only. Each element:

```json
{
  "name": "Café Blume",
  "city": "Berlin",
  "address": "Kastanienallee 22, 10435 Berlin",
  "website": "https://cafeblume.de",
  "instagram": null,
  "email": null,
  "phone": null,
  "venue_type": "specialty_cafe",
  "source_label": "osm",
  "osm_id": "987654321",
  "raw_snippet": "Specialty coffee, own roasting, direct trade beans from Ethiopia..."
}
```

**`source_label` values:** `"web"`, `"osm"`, `"editorial"`, `"yelp_snippet"`, `"ta_snippet"`

**`osm_id`:** OSM node or way ID as a string. Only present for `source_label: "osm"`. Set to `null` for all other sources. Used for exact dedup — never fuzzy-match a candidate that has an `osm_id`.

---

# Anti-hallucination rules

- Never invent a venue not found in a source. If a search returns zero results for a query, report 0 candidates for that query — do not fill the quota by inventing names.
- Do not fill `address`, `email`, or `phone` fields by inference. Only write what the source explicitly contains.
- If a result URL is yelp.com, tripadvisor.com, google.com/maps, booking.com, lieferando.de, thefork.com, or any other aggregator domain: set `website: null`. Do not use aggregator URLs as venue websites.
- Mark `source_label` accurately — never label a WebSearch result as `"osm"`.
- City collision: if a search result shows a venue in the wrong country (e.g. "Berlin, NJ" when targeting "Berlin, DE"), discard it. Check for US state codes, US ZIP format (5 digits), or country-name indicators in the address.
