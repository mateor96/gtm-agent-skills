# Example: Bad Profile vs. Good Profile

This shows the same lead enriched poorly and then correctly. Use it to calibrate what the profile prompt should produce.

---

## The lead

**Name:** Wildflower Café  
**City:** Bristol, UK  
**Website:** wildflowercafe.co.uk  
**Instagram:** @wildflowercafe_bristol (4,200 followers)

---

## Bad profile (what to avoid)

```
LEAD PROFILE: Wildflower Café, Bristol

FACTUAL PROFILE:
Wildflower Café is a wonderful café in Bristol. They seem to have amazing coffee
and food. Very popular with locals.

VIBE & BRAND ANALYSIS:
The vibe is very unique and cozy. The café has a fantastic atmosphere that customers
love. Their Instagram is incredible and shows beautiful photos.

[YOUR_PRODUCT] FIT: HIGH
Wildflower Café would be a perfect fit for [YOUR_PRODUCT]. They clearly care about
quality and would love to offer it to their customers. Their fantastic brand aligns
well with what we offer.

OUTREACH ANGLE:
Reach out via email about a wholesale partnership. Explain the benefits of
[YOUR_PRODUCT] and offer a sample.
```

**Why this is bad:**

- **Forbidden words:** "wonderful", "amazing", "fantastic", "incredible", "unique", "perfect" — all banned by the prompt rules
- **No verifiable facts:** no address, no hours, no founded year, no owner name, no sourcing info
- **Vague vibe:** "cozy atmosphere" says nothing; interior style, pricing tier, and demographic are all missing
- **FIT reasoning is circular:** it says "they care about quality" without citing one specific signal
- **Outreach angle is generic:** "reach out via email about a wholesale partnership" is what anyone would say; there is no hook, no channel rationale, no specific anchor
- **Notes length:** ~400 chars — acceptable for a no-web-presence lead but not when a website and active Instagram exist

---

## Good profile (what to produce)

```
LEAD PROFILE: Wildflower Café, Stokes Croft, Bristol

FACTUAL PROFILE:
Stokes Croft, Bristol BS1 3QY. Opened 2019 (per website). Owner: Priya Nair,
listed as "founder and head roaster" on About page. Specialty coffee café with
in-house roastery. Beans sourced direct-trade from producers in Ethiopia and
Colombia (website claim, unverified certifications). Hours: Mo–Fr 8–17, Sa 9–17,
Su closed. Website: wildflowercafe.co.uk. Instagram @wildflowercafe_bristol,
4,200 followers. No delivery platform presence found.

VIBE & BRAND ANALYSIS:
Scandinavian-minimal interior, exposed brick, raw oak shelving (Instagram photos).
Brand voice: measured, producer-focused. Bio reads: "We roast slow, source direct,
and let the farmers speak." Demographic: 25–40 Bristol creative/tech workers,
single-origin converters. Pricing tier €€ (flat whites £4.20, filter £3.80 per
Instagram story). Sustainability messaging present but not certified (per website).

[YOUR_PRODUCT] FIT: HIGH
Own roastery with direct-trade sourcing signals a buyer who evaluates ingredient
provenance — the exact conversation [YOUR_PRODUCT]'s origin story opens. "Let the
farmers speak" brand voice maps directly to single-estate positioning. No premium
alternative beverage visible on menu (opportunity, not existing supplier).

OUTREACH ANGLE:
DM @wildflowercafe_bristol on Instagram. Lead with producer-to-cup framing: "You
let your coffee farmers speak — we do the same for our [YOUR_ORIGIN] farmers."
Offer a sample with a one-page farm origin sheet. Ask if they'd consider adding
a [YOUR_FORMAT] to their weekend menu alongside filter.
```

**Why this is good:**

- **Verifiable facts cited with sources:** owner name + source ("per About page"), founding year ("per website"), sourcing claims marked "(website claim, unverified)"
- **Vibe is specific:** names the interior aesthetic, quotes the brand bio verbatim, gives a concrete price signal
- **FIT reasoning cites two signals:** sourcing philosophy (factual) + brand voice (brand), and notes what's absent from the menu
- **Outreach angle is tactical:** specific channel (Instagram DM), specific hook (mirrors their own language), specific offer (sample flight + origin sheet), specific ask (weekend menu add)
- **Length:** ~1,150 chars — within the 1,000–1,500 target

---

## Summary: the five most common profile failures

| Failure | Fix |
|---|---|
| Forbidden adjectives (amazing, unique, etc.) | Describe specifically: "4,200 followers", "£4.20 flat white" |
| Invented or unconfirmed facts stated as certain | Add "(per website)", "(unverified)", or omit |
| Generic FIT reasoning | Name the specific signal driving the score |
| Generic outreach ("reach out about wholesale") | Give channel + hook + offer + ask |
| Short profile when web presence exists | Fetch About, Instagram, Menu — dig until you have 4–5 verifiable facts |
