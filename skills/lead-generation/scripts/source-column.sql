-- source-column.sql
-- Adds the "Source" column and supporting indexes to your leads table.
-- Run once before the first /generate run. Safe to run again (IF NOT EXISTS guards).
-- Replace YOUR_TABLE with your actual table name (e.g. public.leads).

-- 1. Add Source column (stores where a lead was discovered)
ALTER TABLE YOUR_TABLE
  ADD COLUMN IF NOT EXISTS "Source" TEXT;

-- 2. UNIQUE index on normalized Website URL (dedup safety net for INSERT ON CONFLICT)
-- Normalizes by stripping https://, http://, www. prefix, and trailing slash.
CREATE UNIQUE INDEX IF NOT EXISTS leads_website_unique
  ON YOUR_TABLE (
    lower(
      regexp_replace(
        regexp_replace("Website", '^https?://(www\.)?', '', 'i'),
        '/$', ''
      )
    )
  )
  WHERE "Website" IS NOT NULL;

-- 3. Performance index for pending.sql Source-based queries
CREATE INDEX IF NOT EXISTS leads_source_created_at_idx
  ON YOUR_TABLE ("Source", created_at)
  WHERE "Source" IS NOT NULL;

-- Verify after running:
-- SELECT column_name, data_type
-- FROM information_schema.columns
-- WHERE table_name = 'leads' AND column_name = 'Source';
--
-- SELECT indexname FROM pg_indexes WHERE tablename = 'leads';
-- Expected: leads_website_unique, leads_source_created_at_idx

-- Note on UNIQUE index conflicts:
-- If the index creation fails because the table already has duplicate Website values,
-- run this to find them first:
--   SELECT "Website", COUNT(*) FROM YOUR_TABLE
--   WHERE "Website" IS NOT NULL
--   GROUP BY "Website" HAVING COUNT(*) > 1;
-- Then deduplicate manually before re-running this script.
