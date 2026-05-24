# ICP Configuration — /generate skill

This file is the single source of truth for your Ideal Customer Profile.
Edit it before running `/generate` for the first time.
All prompts in this skill read this file — never duplicate ICP settings elsewhere.

Replace every bracketed placeholder before use. The skill will abort if it finds
unfilled `[YOUR_...]` placeholders.

---

## YOUR_PRODUCT

**Product name:** [YOUR_PRODUCT — e.g. "Satsuki Matcha — ceremonial-grade Japanese matcha powder"]
**One-line description:** [What it is and why a venue buys it from you]
  Example: "Uji-sourced ceremonial matcha, sold wholesale to independent cafés and wellness studios
  that want a premium Japanese tea offering with a traceable farm origin."
**Wholesale minimum order:** [e.g. 6 units / €90]
**Price tier:** [e.g. premium — €22–28 per unit at retail]
**Key differentiators:** [2–3 specific points that separate your product from alternatives]

---

## ICP_VENUE_TYPES

List every venue category you want to generate leads for. Be specific — the discover prompt
uses these labels to build search queries.

**Primary categories (highest priority — always target):**
- [e.g. specialty_cafe]
- [e.g. tea_room]
- [e.g. wellness_studio]

**Secondary categories (lower priority — use when primary volume is thin):**
- [e.g. organic_restaurant]
- [e.g. concept_store_with_cafe]

---

## ICP_EXCLUSIONS

Hard exclusions — discard at pre-screen, do not insert:
- Any venue with > 10 locations nationally (franchise chains)
- Fast food and fast-casual operators
- Hospital and corporate canteens
- Supermarket café counters
- Hotel chains with central F&B procurement
- [Add product-specific exclusions]

Soft exclusions — acceptable in `--permissive` mode, flag for manual review:
- Venue with only one review and no web presence
- Venue open less than 3 months (unverifiable)
- [Add product-specific soft exclusions]

---

## ICP_SIGNALS

Positive signals — raise pre-screen confidence:
- [e.g. specialty coffee or single-origin tea sourcing language]
- [e.g. organic certification (EU Organic, Demeter, AB, EKO)]
- [e.g. own production or direct-trade ethos]
- [e.g. independent ownership confirmed (Impressum, About page)]
- [e.g. premium price positioning (€€ or above)]
- [e.g. featured in a quality editorial or award list]

Negative signals — lower pre-screen confidence:
- [e.g. "affordable", "budget", "family prix fixe" positioning language]
- [e.g. visible franchise indicators (standard menu, corporate About page)]
- [e.g. located in a transport hub with captive-audience pricing]

---

## ICP_GEOGRAPHY

List markets in priority order. Each entry controls source language and coverage expectations.

```
Market: [ISO code, e.g. DE]
  Language for search queries: [e.g. German]
  Primary sources: [e.g. Overpass API, Google search, Falstaff guide]
  Legal disclosure page: [e.g. Impressum (DE/AT/CH), Mentions légales (FR), Colofon (NL)]
  Coverage quality: [HIGH / MEDIUM / WEAK — honest assessment for Overpass OSM data density]
```

Add one block per target market. Examples:
```
Market: DE
  Language: German
  Legal disclosure: Impressum
  Overpass coverage: HIGH (Berlin, Hamburg, Munich, Cologne, Frankfurt, Stuttgart)

Market: AT
  Language: German
  Legal disclosure: Impressum
  Overpass coverage: HIGH (Vienna), MEDIUM (Graz, Salzburg)

Market: FR
  Language: French
  Legal disclosure: Mentions légales
  Overpass coverage: MEDIUM (Paris strong, other cities patchy)

Market: NL
  Language: Dutch
  Legal disclosure: Colofon / KvK-number page
  Overpass coverage: HIGH (Amsterdam, Rotterdam, Utrecht)

Market: UK
  Language: English
  Legal disclosure: About/Team page (no mandatory Impressum)
  Overpass coverage: MEDIUM (London good, elsewhere variable)
```

---

## ICP_EDITORIAL_SOURCES

City-specific guides worth fetching as Tier 1 editorial sources. List only URLs
the operator has verified are WebFetch-accessible (HTML, not JS-only).

Format: `- [description] — [URL pattern]`

Example entries:
```
Germany:
- Falstaff restaurant guide (DE) — falstaff.com/de/restaurant
- The Spaces venue discovery — thespaces.de/<city>
- Specialty Coffee Guide Germany — specialtycoffeeguide.de

Austria:
- Falstaff Austria — falstaff.com/at/restaurant

France:
- Le Fooding — lefooding.com
- Time Out Paris — timeout.com/paris

Netherlands:
- Time Out Amsterdam — timeout.com/amsterdam

UK:
- Time Out [city] — timeout.com/<city>
- The Guardian Food — theguardian.com/food
```

---

## ICP_SEARCH_QUERIES

WebSearch query templates per language. Replace `{city}` at run time with the target city name.
Run 2–4 queries per discovery pass. Use language-appropriate templates for the target market.

**German (DE / AT / CH):**
```
[YOUR_PRODUCT_KEYWORD] café {city}
Bio Café Tee {city}
specialty coffee {city}
Yoga Studio Café Wellness {city}
Feinkost Deli {city}
site:falstaff.com {city} café
```

**French (FR):**
```
café [YOUR_PRODUCT_KEYWORD] bio {city}
salon de thé {city}
site:lefooding.com {city}
```

**Dutch (NL / BE):**
```
specialty koffie [YOUR_PRODUCT_KEYWORD] {city}
thee salon biologisch {city}
```

**English (UK / US):**
```
specialty coffee [YOUR_PRODUCT_KEYWORD] café {city}
wellness café {city}
site:timeout.com {city} café
```

Replace `[YOUR_PRODUCT_KEYWORD]` with a 1–2 word product descriptor (e.g. "matcha", "cold brew", "kombucha").

---

## EXAMPLE: FILLED CONFIGURATION (SATSUKI MATCHA)

This is a complete filled-in example using the origin product of this framework.
Use it as a reference when filling in the sections above.

**YOUR_PRODUCT:** Satsuki Matcha — ceremonial-grade Japanese matcha and hojicha, sourced from Uji,
Kyoto. Sold wholesale in 30g tins to independent hospitality venues across Europe.
Minimum order: 6 tins / €90. Price: premium (€22–25 per tin retail).
Differentiators: single-origin (Uji farm traceable), ceremonial grade (not culinary),
minimal packaging for specialty shelf display, bilingual DE/EN materials.

**ICP_VENUE_TYPES primary:**
- specialty_cafe (independent cafés with specialty coffee or tea focus)
- matcha_cafe (cafés with matcha as a menu centerpiece)
- tea_room (dedicated loose-leaf or ceremonial tea venues)
- health_food_cafe (whole-food, plant-based, clean-eating positioning)
- yoga_studio_with_cafe (yoga or movement studios with an attached café or retail shelf)
- wellness_studio (holistic wellness centers, meditation studios)

**ICP_VENUE_TYPES secondary:**
- organic_restaurant (certified organic sourcing or zero-waste ethos)
- deli_fine_food (delicatessen or fine-food shops with curated beverage shelf)
- concept_store_with_cafe (lifestyle concept stores with in-house café)

**ICP_EXCLUSIONS hard:**
- Chains > 10 locations (Starbucks, Costa, The Coffee Fellows national scale)
- Fast food (McDonald's, Subway, Burger King and equivalents)
- Hospital, airport, corporate canteens
- Supermarket counters (REWE To Go, Edeka Bistro)
- Hotel chains with central procurement (Marriott, Hilton, NH Hotels, Accor mid-tier+)

**ICP_SIGNALS positive:**
- Existing matcha or ceremonial tea offering on menu
- Specialty coffee sourcing ethos (direct trade, single origin)
- Organic certification (Bio-Siegel, EU Organic, Demeter, AB, EKO)
- Zero-waste or sustainability ethos explicitly mentioned
- Own roastery or own production
- Japanese or East Asian culinary influence
- Independent ownership confirmed (Impressum names a person, not a GmbH only)
- Premium price positioning (flat white €4+, tea €5+)

**ICP_SIGNALS negative:**
- "Affordable", "budget", "family prix fixe" language
- Standard franchise template website
- No tea or specialty beverage visible on any page
- Transport hub location (airport, main station)

**ICP_GEOGRAPHY:**
Markets in priority order: DE, AT, CH, FR, NL, UK
DE: German, Impressum, Overpass HIGH (Berlin, Hamburg, Munich, Cologne, Frankfurt)
AT: German, Impressum, Overpass HIGH (Vienna), MEDIUM (Graz, Salzburg)
CH: German/French by canton, Impressum, Overpass HIGH (Zurich), MEDIUM (Basel, Geneva)
FR: French, Mentions légales, Overpass MEDIUM
NL: Dutch, Colofon/KvK, Overpass HIGH (Amsterdam, Rotterdam, Utrecht)
UK: English, About/Team page, Overpass MEDIUM

**ICP_EDITORIAL_SOURCES:**
DE: falstaff.com/de/restaurant, thespaces.de, specialtycoffeeguide.de
AT: falstaff.com/at/restaurant
CH: falstaff.com/ch/restaurant
FR: lefooding.com, timeout.com/paris
NL: timeout.com/amsterdam
UK: timeout.com/london, theguardian.com/food

**ICP_SEARCH_QUERIES (German):**
matcha café {city}, specialty coffee matcha {city}, Bio Tee Café {city},
Yoga Studio Café {city}, site:falstaff.com {city} café, site:thespaces.de {city}

---

## BLANK TEMPLATE

Copy this section to reset the ICP for a new product:

```
YOUR_PRODUCT: [product name + one-sentence description]
ICP_VENUE_TYPES primary: [list]
ICP_VENUE_TYPES secondary: [list]
ICP_EXCLUSIONS hard: [list]
ICP_EXCLUSIONS soft: [list]
ICP_SIGNALS positive: [list]
ICP_SIGNALS negative: [list]
ICP_GEOGRAPHY: [markets with language, legal page type, Overpass coverage]
ICP_EDITORIAL_SOURCES: [per-market list]
ICP_SEARCH_QUERIES: [per-language templates with {city} placeholder]
```
