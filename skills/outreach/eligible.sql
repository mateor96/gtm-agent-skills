-- /outreach pick — eligibility query
--
-- Run this via the Supabase MCP execute_sql. Apply --segment / --city / --limit
-- overrides in the skill before execution.
--
-- All conditions must hold:
--   * lead_status is 'new' (never been drafted)
--   * not on the do-not-contact list
--   * has an email address
--   * Fit Score is 3 or 4 (only high-fit leads)
--   * Notes are substantive (>= 400 chars) — otherwise hook extraction fails
--   * first_contacted_at is NULL (belt-and-suspenders with lead_status)

SELECT
  id,
  "Name", "City", "Country", "Venue Type",
  "Email", "Website", "Instagram", "Address",
  "Contact Person",
  "Fit Score",
  "Notes",
  outreach_score,
  lead_status,
  do_not_contact
FROM YOUR_TABLE
WHERE COALESCE(lead_status, 'new') = 'new'
  AND COALESCE(do_not_contact, false) = false
  AND "Email" IS NOT NULL
  AND "Email" <> ''
  AND "Fit Score" IS NOT NULL
  AND "Fit Score"::numeric >= 3
  AND "Notes" IS NOT NULL
  AND length("Notes") >= 400
  AND first_contacted_at IS NULL
  -- Optional filters injected by the skill:
  --   AND lower("City") LIKE '%munich%'
  --   AND "Venue Type" ILIKE 'café%'
ORDER BY "Fit Score" DESC, outreach_score DESC NULLS LAST, random()
LIMIT 5;
