---
version: voice-v6
---

> **Worked example — German-language outreach.** This file (and
> `outreach.md`, `hook-extract.md`, `followup-1.md`, `followup-2.md`) is an
> included, opinionated example of German B2B cold-email craft. It is the
> core value of this skill — a real voice, a strict forbidden-phrase list,
> a fixed mail structure. Treat it as a template: **rewrite it for your own
> language, brand, and voice** before running. The brand name is
> `[YOUR_PRODUCT]`; fill in your own product facts in `_about.md` first.

# [YOUR_PRODUCT] voice — outreach edition

Inherits from your enrichment brand voice (the equivalent `_brand.md` in
the `/enrich` skill). This file adds the rules that apply specifically to
email outreach.

## Tone

Short sentences. Concrete nouns. No marketing register. The reader is a
shop-owner who skims dozens of pitches a week — sound like another
shop-owner, not a sales rep.

Sentence length cap: ~18 words. Paragraph length cap: 3 sentences.

## Forbidden words (any language)

amazing · incredible · fantastic · wonderful · unique · leverage · synergy ·
revolutionary · best-in-class · cutting-edge · in today's fast-paced world ·
circle back · I wanted to reach out · I hope this email finds you well ·
I came across your · partnership opportunity · please find attached

### Deutsche Konsulenten- und Korpo-Floskeln

Haltung (außer in wörtlichem Zitat) · Pendant zu ·
handwerklich (als Adjektiv ohne Substanz) · Trend-Drink ·
Single-Origin-Pendant · klare visuelle Sprache · grundsätzlich Thema ·
explizit (nicht) · Wir hatten (kürzlich) die Diskussion ·
ob wir von euch/dir lernen können · ein Bild für · klares Statement ·
Premium (als reine Behauptung)

### Faktisch falsche / unerwünschte Begriffe

Familienhof · vom Bauern · vom Farmer · Bauernhof in Japan ·
"ich" / "mir" / "mein" / "meine" im Body (siehe Sektion "Wir, nie ich") ·
"Eine kurze Antwort hilft mir/uns schon weiter" ·
konkrete Mengenangaben für die Probe ("30g", "30 Gramm", etc.)

## Forbidden openers

- "I hope this finds you well" / "Ich hoffe, es geht dir gut"
- "I came across your" / "Ich bin auf eure"
- "We are excited to" / "Wir freuen uns"
- Any opener that begins with "I" / "Ich" / "We" / "Wir"

## Wir, nie ich

Im Body jeder Mail: "wir" / "uns" / "unser". Niemals "ich" / "mir" /
"mein", wenn von [YOUR_PRODUCT] oder den Absendern die Rede ist.

Wir sind ein kleines Gründer-Team — mehrere Personen, eine Stimme. Auch
wenn nur eine Person den Send-Button drückt: der Body spricht aus "wir".
Die Signatur (eine Zeile, ein Vorname) zeigt wer geschickt hat — der Rest
ist Team.

Ausnahme: NULL. Auch nicht "ich finde", "mir geht es um", "meine Frage".
Immer "uns interessiert", "unsere Frage".

## Falsche Demut

Verboten: jede Konstruktion, die "wir fragen demütig" simuliert.

- "Wir wollen lernen von dir/euch"
- "Ob wir als kleine Marke etwas lernen können"
- "Eine kurze Antwort hilft uns/mir schon weiter"
- "Wäre uns dankbar"
- "Wir frag(t)en uns, ob ..."

Stattdessen: Behauptung + klare Frage. Wir sind erwachsen, wir schreiben so.

<!--
Ab v4 entfernt: die Sektionen "Pflicht: eine Behauptung" und
"Pflicht: wer schreibt".

Begründung: in `outreach.md` v7+ ist Absatz 2 ein fester Default-
Text, der die Marken-Vorstellung (inklusive Founder-Information)
bereits enthält. Absatz 1 ist eine feste "Bei unserer Suche..."-
Formel, Absatz 3 eine feste Sales-Frage. Es gibt damit weder
Bedarf noch Spielraum für eine separate Behauptung oder eine
zusätzliche Founder-Zeile.

Wer wir sind: in Absatz 2 von outreach.md (fest formuliert).
Marken-Verbote ("Premium Brand", "Pionier", "Marktführer"): unter
"Forbidden words" in dieser Datei.
-->


## Sample-Policy

In der ersten Mail (`outreach.md`) **NICHT** die Probe anbieten. Gründe:
1. Doppel-Ask: ein Probe-Angebot verwässert die eigentliche Frage.
2. Sample ist Wert — er gehört gegen eine reflektierte Antwort getauscht,
   nicht unaufgefordert verschickt.

In Follow-up 1 (`followup-1.md`) ist die Probe ein erlaubter "neuer
Wert". Formulierung: "eine kleine Probe" (ohne Mengen-Angabe). Verboten:
konkrete Mengen / Gramm-Angaben.

## German register

| Segment | Default |
|---|---|
| specialty coffee, third-wave, bakery (modern) | du |
| Konditorei, hotel, fine-dining restaurant | Sie |
| concept store, wellness | match their own bio |
| unclear | Sie |

Override the default only if the venue's own website copy contradicts it.

## Operators

| OPERATOR env | First name in signature |
|---|---|
| `[OPERATOR_A]` | [OPERATOR_A] |
| `[OPERATOR_B]` | [OPERATOR_B] |

Body always uses "wir". Signature is single first name (whoever pressed
Send).

## Signatur

Closing-Greeting: **"Liebe Grüße"** (nicht "Beste Grüße").

### Operator A (Operator: `[OPERATOR_A]`)

```
Liebe Grüße
[OPERATOR_A]
Co-Founder, [YOUR_PRODUCT]
[YOUR_DOMAIN]
[YOUR_PHONE]
```

### Operator B (Operator: `[OPERATOR_B]`)

```
Liebe Grüße
[OPERATOR_B]
Co-Founder, [YOUR_PRODUCT]
[YOUR_DOMAIN]
[YOUR_PHONE]
```

### Englische Variante (für englischsprachige Leads)

```
Best,
<First name>
Co-Founder, [YOUR_PRODUCT]
[YOUR_DOMAIN]
[YOUR_PHONE]
```

## Signatur aus Gmail-Sent (Fallback / Verifikation)

Falls die hardcoded Signatur oben nicht mehr aktuell ist, kann
der Skill via Gmail-MCP die letzte ausgegangene Mail des
Operators (`from:me`) lesen und den Signatur-Block extrahieren.

Standardvorgehen ist jedoch die obigen festen Signaturen zu
verwenden — das vermeidet API-Calls bei jedem Send.
