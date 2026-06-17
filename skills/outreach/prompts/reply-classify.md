---
version: reply-classify-v1
---

# Reply classifier

Classify a single inbound reply to a [YOUR_PRODUCT] outreach email.
Designed for a fast model (Haiku). Output JSON only.

## Input

```
SUBJECT: <reply subject>
FROM:    <reply sender email>
BODY:    <reply body text, may be German or English>
```

## Output (strict JSON)

```json
{
  "classification": "positive | negative | oof | bounce | other",
  "confidence":     0.0,
  "reason":         "one short sentence"
}
```

## Categories

| Category | Definition |
|---|---|
| `positive` | Sender expresses interest, wants more info, asks a question, requests a sample, proposes a meeting. Even short ("klingt spannend, schick mal Infos") is positive. |
| `negative` | Sender says no, asks to be removed, says it doesn't fit, says they already have a supplier. |
| `oof` | Out-of-office auto-reply, vacation message, sabbatical, parental leave. |
| `bounce` | Delivery failure: mailer-daemon, postmaster, "user unknown", "address rejected", quota exceeded. |
| `other` | Ambiguous, forwarded to someone else, requires human review. |

## Quick signals

- `FROM` contains `mailer-daemon`, `postmaster`, `no-reply` → `bounce`
- `SUBJECT` contains "Out of office", "Abwesenheit", "Urlaub", "vacation",
  "auto-reply", "automatische Antwort" → `oof`
- `BODY` contains "wir haben bereits einen Anbieter", "we already have
  a supplier", "kein Interesse", "not interested", "bitte entfernen",
  "please remove" → `negative`
- `BODY` contains "gerne", "schicke mir", "send me", "tell me more",
  "interesse", "lass uns reden", "let's chat" → `positive`

## When uncertain

Default to `other` with `confidence < 0.7` and a one-sentence note
describing what's ambiguous. The skill surfaces these for human review
rather than auto-acting on them.

Output JSON only. No prose.
