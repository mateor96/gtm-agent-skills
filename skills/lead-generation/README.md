# /generate — Lead Generation Skill

> 🚧 Planned. This skill is not yet implemented.

## What it will do

Discover new B2B prospects matching your ICP (Ideal Customer Profile) and write them into your leads table.

## Planned sources

- Google Maps / Places API search by category + city
- Instagram hashtag/location scraping
- Directory sites (Yelp, TripAdvisor, OpenStreetMap Overpass API)
- LinkedIn company search (for B2B service businesses)
- Editorial and curated city guides (local food media, award shortlists, etc.)

## Planned argument grammar

```
/generate --city=Hamburg --category=specialty-coffee --limit=50
/generate --source=google-maps --query="matcha café" --city=Berlin
/generate --source=instagram --hashtag=specialtycoffee --geo=Munich
```

## Planned output

Each discovered venue is written to `public.leads` with:
- Name, City, Website, Instagram (if found)
- Venue Type (inferred from source category)
- Source field populated (e.g. `google-maps-search`)
- Notes, Fit Score, Contact Person left NULL for `/enrich` to fill

## Design notes

- Deduplication by website URL + name similarity before writing
- Rate limiting and respectful scraping built in
- Works alongside `/enrich` — generate first, enrich second

## Contributing

If you implement this skill, follow the pattern from `../lead-enrichment/` and open a PR.
