# Sample Lead Profile

This is a redacted example of a full lead profile written by the enrichment agent.
Use it as a calibration reference when reviewing agent output quality.

---

**Raw DB record (before enrichment):**
```
Name:        Rosewood Coffee
City:        Hamburg
Venue Type:  Café
Website:     rosewoodcoffee.de
Instagram:   @rosewoodcoffee
Notes:       Specialty coffee in Eimsbüttel. Good vibes.  (43 chars — too thin)
Fit Score:   NULL
Contact:     NULL
```

---

**After enrichment:**

```
LEAD PROFILE: Rosewood Coffee, Eimsbüttel, Hamburg

FACTUAL PROFILE:
Address: Beim Schlump 14, 20144 Hamburg. Opened 2021 by Jana Kemper and Lukas Vogt.
Specialty coffee bar. House roast from Elbgold (Hamburg). Guest roasters rotated monthly.
Menu: espresso drinks, V60 pour-over, oat/almond milk, seasonal cake from local bakery
Kringel & Kruste. No hot food. Tue–Fri 8–17, Sa–So 9–17. Google 4.9 (140 ratings).
Instagram: @rosewoodcoffee, 6.2K followers.

VIBE & BRAND ANALYSIS:
Japandi-minimal interior — white walls, pale oak furniture, single ceramic pour-over station
as focal point. Brand voice: quiet and considered. Website bio reads "we believe good coffee
needs nothing more than attention." Clientele: Eimsbüttel design professionals and students,
28–45. Price tier: €€. Strong media presence — Geheimtipp Hamburg named it "Hamburg's most
serene café" in 2023.

[YOUR_PRODUCT] FIT: HIGH
Own-roast specialty coffee and monthly guest roaster program signal premium sourcing ethos
directly aligned with single-origin [product] positioning. Existing alternative milk range
(oat + almond) and wellness-adjacent clientele indicate openness to premium specialty
beverages. "Quiet" brand voice and minimalist aesthetic match [product]'s Japanese-influenced
identity. No [product] detected on menu — first-mover opportunity.

OUTREACH ANGLE:
Email jana@rosewoodcoffee.de (found in Impressum). Lead with terroir: "You rotate guest
roasters by origin — our [product] comes from [origin], [specific detail]. One SKU, one
origin, no blending." Offer a sample kit + a one-page origin card formatted to match their
existing guest roaster cards. Follow up after 1 week via Instagram DM if no email response.
```

---

**Written to DB:**
```
Notes:       [1,340 chars — full profile above]
Fit Score:   4
Contact:     Jana Kemper, Co-Founderin
updated_at:  2026-05-23T10:14:32Z
```
