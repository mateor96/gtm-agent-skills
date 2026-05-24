-- create-tile-coverage.sql
-- Creates the tile_coverage table for geographic tile-based scraping.
-- Run once: Supabase Dashboard > SQL Editor, or psql.
-- Then run: python scripts/generate-tiles.py --city=<city>

CREATE TABLE IF NOT EXISTS public.tile_coverage (
  id             TEXT        PRIMARY KEY,   -- "<lat_sw>_<lon_sw>", e.g. "52.45_13.40"
  city           TEXT        NOT NULL,
  bbox_south     FLOAT       NOT NULL,
  bbox_west      FLOAT       NOT NULL,
  bbox_north     FLOAT       NOT NULL,
  bbox_east      FLOAT       NOT NULL,
  status         TEXT        NOT NULL DEFAULT 'pending',
  nodes_found    INT,                       -- total OSM nodes returned by Overpass
  leads_inserted INT,                       -- net new inserts after dedup
  scraped_at     TIMESTAMPTZ,
  created_at     TIMESTAMPTZ DEFAULT NOW(),
  updated_at     TIMESTAMPTZ DEFAULT NOW(),
  CONSTRAINT tile_coverage_status_check
    CHECK (status IN ('pending', 'in_progress', 'done', 'failed'))
);

CREATE INDEX IF NOT EXISTS tile_coverage_city_status_idx
  ON public.tile_coverage (city, status);

CREATE INDEX IF NOT EXISTS tile_coverage_city_id_idx
  ON public.tile_coverage (city, id);
