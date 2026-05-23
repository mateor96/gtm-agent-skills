-- pending.sql — Run these three queries to check enrichment backlog.
-- Replace YOUR_TABLE with your actual table name (e.g. public.leads).
-- Used by /enrich status.

-- 1. Profile task: leads with missing or thin Notes
SELECT COUNT(*) AS profile_pending
FROM YOUR_TABLE
WHERE "Notes" IS NULL OR length("Notes") < 200;

-- 2. Fit score task: leads with Notes but no score yet
SELECT COUNT(*) AS fit_score_pending
FROM YOUR_TABLE
WHERE ("Notes" IS NOT NULL AND length("Notes") >= 200)
  AND "Fit Score" IS NULL;

-- 3. Contact person task: all leads missing a contact
SELECT COUNT(*) AS contact_pending
FROM YOUR_TABLE
WHERE "Contact Person" IS NULL;

-- Combined status view (optional):
SELECT
  COUNT(*) FILTER (WHERE "Notes" IS NULL OR length("Notes") < 200)           AS profile_pending,
  COUNT(*) FILTER (WHERE length("Notes") >= 200 AND "Fit Score" IS NULL)     AS fit_score_pending,
  COUNT(*) FILTER (WHERE "Contact Person" IS NULL)                            AS contact_pending,
  COUNT(*) FILTER (WHERE "Fit Score" = 4)                                    AS fit_4,
  COUNT(*) FILTER (WHERE "Fit Score" = 3)                                    AS fit_3,
  COUNT(*) FILTER (WHERE "Fit Score" = 2)                                    AS fit_2,
  COUNT(*) FILTER (WHERE "Fit Score" = 1)                                    AS fit_1
FROM YOUR_TABLE;
