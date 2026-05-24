-- add-osm-id-column.sql
-- Adds OSM Node/Way ID to YOUR_TABLE for exact dedup of OSM-sourced leads.
-- Run once: Supabase Dashboard > SQL Editor, or psql.
-- Replace YOUR_TABLE with your actual table name (e.g. public.leads).

ALTER TABLE YOUR_TABLE
  ADD COLUMN IF NOT EXISTS "OSM ID" TEXT;

CREATE INDEX IF NOT EXISTS leads_osm_id_idx
  ON YOUR_TABLE ("OSM ID")
  WHERE "OSM ID" IS NOT NULL;
