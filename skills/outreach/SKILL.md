# /outreach — Outreach Agent Skill

Drive B2B outreach for `[YOUR_PRODUCT]` against your leads table and an
append-only events table, all from within one Claude Code session.

Configure the placeholders below before use:
- `YOUR_DB_PROJECT_ID` — your Supabase (or other MCP-connected DB) project ID
- `YOUR_TABLE` — your leads table name (default: `public.leads`)
- `YOUR_EVENTS_TABLE` — your outreach event-log table (default: `public.outreach_events`)
- `[YOUR_PRODUCT]` — your product name, used in generated emails and analytics
- `[YOUR_OUTREACH_INBOX]` — the Gmail address the operator sends from
- `[YOUR_DOMAIN]` — your website domain, used in the signature
- `[YOUR_PHONE]` — phone number for the signature
- `[YOUR_CONTACT_EMAIL]` — public contact address

The agent does five things, all from within one Claude Code session:

1. **Pick** eligible leads from the database.
2. **Generate** a personalized first-touch email (in-session — that's the model).
3. **Draft** the email in Gmail via the Gmail MCP.
4. **Sync** state from Gmail back to the database (detect sends, replies, bounces).
5. **Followup** non-responders on a 7-day cadence, max twice.

## Argument grammar

```
/outreach                                   # auto: status check, suggest next action
/outreach status                            # pending counts per stage
/outreach pick                              # draft 5 first-touches
/outreach pick --segment=cafe --limit=10    # filtered draft batch
/outreach pick --city=Munich --limit=5
/outreach sync                              # detect sends, replies, bounces
/outreach followup --limit=10               # draft followups for non-responders
/outreach pipeline                          # full pipeline view
/outreach mark-sent <lead_id>               # manual: flip drafted→contacted
/outreach skip <lead_id> --reason="..."     # exclude a lead permanently
/outreach --dry-run                         # plan, do not write
```

## Operator identity

Read the `OUTREACH_OPERATOR` env var. If not set, ask: "Which operator are
you?" (e.g. `[OPERATOR_A]` or `[OPERATOR_B]`) before generating anything.
The value drives:
- the signature first-name in generated emails
- the `operator` field on every event row

## Prompt versions (CRITICAL for later analysis)

Every prompt file under `prompts/*.md` has YAML frontmatter
`version: <name>-vN`. Before each turn, read those values and record them
on every event row you insert. Bump the version in the file's frontmatter
whenever the prompt body changes.

The skill writes `prompt_version` (the value from `outreach.md` or the
relevant followup) on each event. It writes additional component versions
into `payload` jsonb: `{hook_version, voice_version, classify_version}`.

## /outreach pick — step by step

1. **Acquire lock.** Check `.locks/outreach.lock`. If present and < 30 min
   old → abort. Otherwise write the lock with the current ISO timestamp.

2. **Read prompt versions** from frontmatter of `_voice.md`,
   `outreach.md`, `hook-extract.md`.

3. **Run eligibility query.** Use `eligible.sql` via the Supabase MCP
   `execute_sql`. Apply `--segment`, `--city`, `--limit` filters as
   additional WHERE clauses. Default limit: 5.

4. **For each lead in the batch:**

   a. **Extract hook.** Run the prompt in `prompts/hook-extract.md`
      against `LEAD.Notes`. Get `{venue_observation, product_bridge, confidence}`.

   b. **Refuse if no hook.** If the hook prompt returns null components or
      `confidence < 0.75`:
      ```sql
      INSERT INTO YOUR_EVENTS_TABLE
        (lead_id, event_type, prompt_version, operator,
         fit_at_send, segment_at_send, guard_result, payload)
      VALUES (..., 'guard_rejected', <outreach-version>, <operator>,
              <fit>, <segment>, 'no_hook',
              jsonb_build_object('hook_reason', <reason>));
      ```
      Skip this lead. Continue with the next.

   c. **Detect LANGUAGE.** If the website hostname is `.de`, `.at`, or
      `.ch` AND Notes contain German, `LANGUAGE='de'`. If `.com` and Notes
      look English-leaning, `LANGUAGE='en'`. If unclear, ask the operator
      or skip with `guard_result='language_unclear'`.

   d. **Pick SEGMENT.** Use the `Venue Type` column as a first cut, then
      refine from Notes. Map:
      - café, specialty coffee, roastery → `cafe`
      - concept store, shop, retail → `concept_store`
      - bakery, Konditorei, Bäckerei → `bakery`
      - yoga, studio, retreat, wellness → `wellness`
      - restaurant, bistro, gastronomy → `restaurant`

   e. **Generate email.** Compose a system+user pair following
      `prompts/outreach.md`. Output JSON:
      `{subject, body, hook_used_in_body, confidence, refused_reason}`.

   f. **Run guards.** Programmatic checks (not LLM):
      - subject length 35–60 → else `guard_result='subject_length'`
      - body word count 80–180 → else `guard_result='body_length'`
      - body contains contact-person first name OR venue name OR hook
        phrase → else `guard_result='no_personalization'`
      - body does not match forbidden-phrase regex (see Forbidden List
        below) → else `guard_result='forbidden_phrase'`
      - `confidence >= 0.7` → else `guard_result='low_confidence'`
      - language heuristic: if `LANGUAGE='de'`, body must contain at least
        one ä/ö/ü/ß or common German word — else
        `guard_result='language_mismatch'`

      On any failure: INSERT a `guard_rejected` event (same shape as
      step b, plus `subject` and `body` columns so we can review what
      almost-passed). Skip the lead.

   g. **Create Gmail draft.** Call Gmail MCP `create_draft` with:
      ```
      to:      LEAD.Email
      subject: <generated subject>
      body:    <generated body>
      ```
      Capture `draft_id` and `thread_id` from the response.

   h. **INSERT event row:**
      ```sql
      INSERT INTO YOUR_EVENTS_TABLE
        (lead_id, event_type, campaign_step,
         prompt_version, operator,
         subject, body,
         fit_at_send, segment_at_send,
         gmail_thread_id, payload)
      VALUES
        (<lead.id>, 'drafted', 1,
         <outreach-version>, <operator>,
         <subject>, <body>,
         <fit>, <segment>,
         <thread_id>,
         jsonb_build_object(
           'hook_text', <hook_text>,
           'hook_type', <hook_type>,
           'hook_used_in_body', <bool>,
           'language', <LANGUAGE>,
           'gmail_draft_id', <draft_id>,
           'voice_version', <voice-version>,
           'hook_version', <hook-version>));
      ```

   i. **UPDATE lead:**
      ```sql
      UPDATE YOUR_TABLE
      SET lead_status = 'drafted',
          outreach_gmail_thread_id = <thread_id>,
          updated_at = now()
      WHERE id = <lead.id>;
      ```

   j. **Append JSONL log** to `logs/outreach-<ISO>.jsonl`.

5. **Release lock.** Delete `.locks/outreach.lock`.

6. **Report.** Per-lead one-line summary + final tally:
   `picked: N  drafted: K  skipped: M (by reason: …)`. Surface the Gmail
   drafts URL so the operator can review.

## /outreach sync — step by step

Runs three things in one pass: detect sends, detect replies, detect bounces.

1. **Detect sends.** For each lead WHERE `lead_status IN ('drafted', 'followup_drafted')`:
   - Call Gmail MCP `get_thread(outreach_gmail_thread_id)`
   - If the draft is gone AND the thread has a sent message from
     `[YOUR_OUTREACH_INBOX]`:
     - INSERT event_type='sent', `event_at=<gmail sent_at>`,
       `gmail_message_id=<id>`
     - UPDATE lead:
       - If `lead_status='drafted'`: set `lead_status='contacted'`,
         `first_contacted_at = COALESCE(first_contacted_at, <sent_at>)`,
         `last_contacted_at = <sent_at>`
       - If `lead_status='followup_drafted'`: set `lead_status='contacted'`,
         `last_contacted_at = <sent_at>`, `followup_count = followup_count + 1`

2. **Detect replies.** For each lead WHERE `lead_status IN ('contacted')`
   AND `last_contacted_at > now() - interval '60 days'`:
   - Call Gmail `get_thread`
   - For each inbound message newer than `last_reply_at`:
     - If sender is `mailer-daemon`/`postmaster`/`no-reply` → bounce path
     - Else → classify with `prompts/reply-classify.md` (use Haiku model
       for speed if available; a larger model otherwise)
     - INSERT event_type='replied' with `reply_text`, `reply_classification`,
       `reply_classification_confidence` in payload
     - UPDATE lead based on classification:
       - `positive` → `lead_status='replied'`, `last_reply_at`
       - `negative` → `lead_status='replied'`, `last_reply_at`,
         `do_not_contact=true`
       - `oof` → no status change (still 'contacted'), but record
         `last_reply_at` so we don't double-classify
       - `other` → `lead_status='replied'`, `last_reply_at`,
         surface for manual review in the summary
       - `bounce` (rare via this path) → bounce path

3. **Bounce path:** INSERT event_type='bounced', UPDATE lead
   `lead_status='bounced'`.

4. **Dormancy sweep.** UPDATE leads SET lead_status='dormant'
   WHERE lead_status='contacted' AND followup_count >= 2
     AND last_contacted_at < now() - interval '7 days';

5. **Report.**
   - Sends detected: N
   - Bounces: N
   - Replies: positive=N, negative=N, oof=N, other=N (LIST positives prominently)
   - Newly dormant: N

## /outreach followup — step by step

1. **Eligibility:**
   ```sql
   SELECT id, "Name", "Email", "City", "Fit Score", "Notes",
          "Contact Person", followup_count, last_contacted_at,
          outreach_gmail_thread_id, first_contacted_at
   FROM YOUR_TABLE
   WHERE lead_status = 'contacted'
     AND followup_count < 2
     AND last_contacted_at < now() - interval '7 days'
     AND do_not_contact = false
     AND outreach_gmail_thread_id IS NOT NULL
   ORDER BY first_contacted_at ASC
   LIMIT <limit>;
   ```

2. **For each lead:**
   a. Fetch the most recent `sent` event for this lead to get
      ORIGINAL_SUBJECT and ORIGINAL_BODY.
   b. Pick prompt: `followup-1.md` if `followup_count=0`,
      `followup-2.md` if `followup_count=1`.
   c. Generate body (no new hook extraction needed).
   d. Run guards (relaxed body length 30–80).
   e. Call Gmail `create_draft` with `thread_id=<outreach_gmail_thread_id>`
      so it lands in the same thread as a reply.
   f. INSERT event_type='followup_drafted', `campaign_step=followup_count+2`.
   g. UPDATE lead `lead_status='followup_drafted'`.

3. **Report.** Same shape as `/outreach pick`.

## /outreach status

Run these queries via the Supabase MCP and print as a table:

```sql
-- Per-stage counts
SELECT
  COUNT(*) FILTER (WHERE COALESCE(lead_status,'new')='new'
                   AND COALESCE(do_not_contact,false)=false
                   AND "Email" IS NOT NULL
                   AND "Fit Score"::numeric >= 3
                   AND length("Notes") >= 400) AS eligible,
  COUNT(*) FILTER (WHERE lead_status='drafted')          AS drafted,
  COUNT(*) FILTER (WHERE lead_status='contacted')        AS contacted,
  COUNT(*) FILTER (WHERE lead_status='followup_drafted') AS followup_drafted,
  COUNT(*) FILTER (WHERE lead_status='replied')          AS replied,
  COUNT(*) FILTER (WHERE lead_status='bounced')          AS bounced,
  COUNT(*) FILTER (WHERE lead_status='dormant')          AS dormant
FROM YOUR_TABLE;
```

Also print the eligibility broken down by segment / city if useful.

## /outreach pipeline

Show:
- The status counts above
- Last 7 days of events: drafted, sent, replied (by classification), bounced
- Reply-rate-so-far computed from events:
  `positive_replies / sent` over the last 30 days
- Anything that needs human attention (positive replies, ambiguous
  replies, repeated bounces)

## Forbidden List (used by guards)

Regex match (case-insensitive) against body and subject. Any match fails
the guard.

```
\bI hope (this|the|my) (email|message|note) finds you\b
\bich hoffe.*geht.*gut\b
\b(I|we) came across your\b
\b(amazing|incredible|fantastic|wonderful|revolutionary)\b
\bleverag(e|ing)\b|\bsynerg(y|ies)\b
\bcircle back\b
\bI wanted to reach out\b
\bin today'?s fast-paced\b
\bbest-in-class\b
\bcutting[ -]edge\b
\bpartnership opportunity\b
\bplease find attached\b
\bdid you (see|get) my\b
\bjust checking in\b
```

## Locks

Path: `.locks/outreach.lock`
Content: ISO timestamp of lock acquisition.
Stale after 30 min — safe to delete. (`.locks/` is a gitignored runtime
directory, created on first run.)

## Logs

`logs/outreach-<ISO>.jsonl` — one record per action. (`logs/` is a
gitignored runtime directory.) Sample:

```json
{"ts":"2026-05-11T15:42:01Z","lead_id":"...","name":"Wildflower Café","city":"Cologne","action":"drafted","subject":"...","prompt_version":"outreach-v1","operator":"[OPERATOR_A]","hook_type":"owner_name"}
{"ts":"2026-05-11T15:42:02Z","lead_id":"...","name":"Café Beispiel","action":"guard_rejected","guard_result":"no_hook"}
```

## Dry-run

`--dry-run` skips all writes (no Gmail drafts, no SQL writes, no log
writes, no lock files). Prints intended actions. Use before any new
segment / city run.

## Default batch sizes

| Command | Default | Notes |
|---|---|---|
| pick | 5 | Hook extraction + generation per lead is the slowest step |
| sync | unlimited | Read-only against Gmail; fast |
| followup | 10 | No hook extraction; faster |

## When the operator hasn't been asked

If the operator types `/outreach` with no subcommand:
1. Run `status` silently.
2. Surface the most useful next action:
   - if `eligible > 0` and no recent batch → suggest `/outreach pick`
   - if `drafted > 0` for > 1h → suggest reviewing drafts in Gmail
   - if `contacted > 0` and last sync > 2h → suggest `/outreach sync`
   - if `last_contacted_at` for any `contacted` lead < 7d ago → suggest
     `/outreach followup`
3. Don't auto-execute anything.
