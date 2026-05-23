-- schema.sql — Reference table definition for the lead enrichment skill.
--
-- This is a template. Adapt column names and types to your existing schema.
-- Required columns are marked. Optional columns can be omitted — remove
-- the corresponding references in SKILL.md and prompts if you do.
--
-- Tested on PostgreSQL 15+ (Supabase). Adjust syntax for other databases.

CREATE TABLE IF NOT EXISTS public.leads (
  -- Primary key
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),

  -- [REQUIRED] Core identity
  "Name"          text NOT NULL,           -- Venue / company name
  "City"          text,                    -- City or municipality
  "Country"       text,                    -- ISO country code (DE, NL, FR, GB, ...)
  "Address"       text,                    -- Full street address

  -- [REQUIRED] Enrichment input — used to drive research
  "Website"       text,                    -- Homepage URL (NULL = no web presence)
  "Instagram"     text,                    -- Instagram URL or @handle
  "Email"         text,
  "Phone"         text,

  -- [OPTIONAL] Segmentation
  "Venue Type"    text,                    -- Category: Café, Bakery, Yoga Studio, etc.
  "Segment"       text,                    -- Custom segment label for your ICP

  -- [REQUIRED] Enrichment output — written by the /enrich skill
  "Notes"         text,                    -- 5-section lead profile (plain text, ≤ 2000 chars)
  "Fit Score"     smallint                 -- 1–4 integer; NULL = not yet scored
                  CHECK ("Fit Score" BETWEEN 1 AND 4),
  "Contact Person" text,                   -- "Firstname Lastname, Role" or NULL

  -- [OPTIONAL] Outreach tracking — used by the /outreach skill (planned)
  "Outreach Status"  text,                 -- draft / approved / sent / replied / not-interested
  "Outreach Channel" text,                 -- email / instagram-dm / linkedin
  "Outreach Draft"   text,
  "Outreach Sent At" timestamptz,

  -- [REQUIRED] Metadata
  created_at      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now()
);

-- Index for enrichment queue queries (order by created_at, filter by NULL columns)
CREATE INDEX IF NOT EXISTS leads_enrich_queue_idx
  ON public.leads (created_at ASC)
  WHERE "Notes" IS NULL OR length("Notes") < 200;

CREATE INDEX IF NOT EXISTS leads_fit_score_idx
  ON public.leads ("Fit Score");

-- Trigger to auto-update updated_at on any row change
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER leads_updated_at
  BEFORE UPDATE ON public.leads
  FOR EACH ROW EXECUTE FUNCTION set_updated_at();
