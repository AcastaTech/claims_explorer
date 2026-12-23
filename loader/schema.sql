-- src.*  : one table per published dataset, columns as the registry names them.
-- core.* : common Canada-wide tables, filled from src.* by loader/mapping.py.
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS src;
CREATE SCHEMA IF NOT EXISTS core;

CREATE TABLE IF NOT EXISTS core.jurisdictions (
  code text PRIMARY KEY,
  name text NOT NULL,
  cleared_to_publish boolean NOT NULL,   -- false: private use only until the registry agrees
  licence text NOT NULL,
  note text
);

CREATE TABLE IF NOT EXISTS core.datasets (
  name text PRIMARY KEY,                 -- also the table name in src
  jurisdiction text NOT NULL REFERENCES core.jurisdictions,
  url text NOT NULL,
  not_published text[] NOT NULL DEFAULT '{}'  -- fields the registry does not publish, so a blank is not "zero"
);

CREATE TABLE IF NOT EXISTS core.ingestion_runs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  dataset text NOT NULL REFERENCES core.datasets,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  status text NOT NULL DEFAULT 'running' CHECK (status IN ('running','fetched','published','failed')),
  expected_rows bigint,
  rows bigint,
  raw_uri text,
  sha256 text,
  source_date text,                      -- the source's own date for the data, when it gives one
  error text
);

CREATE TABLE IF NOT EXISTS core.tenures (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- our stable ID
  dataset text NOT NULL REFERENCES core.datasets,
  jurisdiction text NOT NULL REFERENCES core.jurisdictions,
  official_id text NOT NULL,
  first_seen timestamptz NOT NULL,
  unlisted_at timestamptz,               -- set when the source stops listing it. Not proof that it lapsed.
  UNIQUE (dataset, official_id)
);

CREATE TABLE IF NOT EXISTS core.tenure_versions (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenure_id bigint NOT NULL REFERENCES core.tenures,
  run_id bigint NOT NULL REFERENCES core.ingestion_runs,
  valid_from timestamptz NOT NULL,       -- when WE first saw these values
  valid_to timestamptz,                  -- null: current
  type text NOT NULL CHECK (type IN ('claim','lease','exploration_licence','permit','patent','licence_of_occupation','other')),
  type_original text,
  mineral text NOT NULL CHECK (mineral IN ('mineral','placer','coal','potash','quarry','surface','other','unknown')),
  status text NOT NULL CHECK (status IN ('active','pending','on_hold','converted','ended','unknown')),
  status_original text,
  name text,
  issue_date date,                       -- official dates
  due_date date,
  end_date date,
  area_ha_reported double precision,
  area_ha double precision,              -- measured on the ellipsoid
  work_dollars numeric,                  -- see work_note for what the registry means by it
  work_required_dollars numeric,
  work_filings integer,
  work_note text,
  holders_original text,
  geom geometry(MultiPolygon, 4326),
  attributes jsonb NOT NULL,             -- every original field
  fingerprint text NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS tenure_versions_current ON core.tenure_versions (tenure_id) WHERE valid_to IS NULL;
CREATE INDEX IF NOT EXISTS tenure_versions_geom ON core.tenure_versions USING gist (geom) WHERE valid_to IS NULL;

CREATE TABLE IF NOT EXISTS core.holders (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  jurisdiction text NOT NULL REFERENCES core.jurisdictions,
  name_original text NOT NULL,
  name_normalized text NOT NULL,         -- for suggesting matches only; holders are never merged on it
  source_holder_id text NOT NULL DEFAULT '',
  looks_like_company boolean NOT NULL,   -- false may be a person: treat the name as personal information
  UNIQUE (jurisdiction, name_original, source_holder_id)
);

CREATE TABLE IF NOT EXISTS core.ownership (
  tenure_version_id bigint NOT NULL REFERENCES core.tenure_versions,
  holder_id bigint NOT NULL REFERENCES core.holders,
  percent numeric,
  PRIMARY KEY (tenure_version_id, holder_id)
);
CREATE INDEX IF NOT EXISTS ownership_holder ON core.ownership (holder_id);

CREATE TABLE IF NOT EXISTS core.ground_status (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  dataset text NOT NULL REFERENCES core.datasets,
  jurisdiction text NOT NULL REFERENCES core.jurisdictions,
  official_id text NOT NULL,
  run_id bigint NOT NULL REFERENCES core.ingestion_runs,
  valid_from timestamptz NOT NULL,
  valid_to timestamptz,
  status text NOT NULL CHECK (status IN ('open','restricted','held','unknown')),
  reason text NOT NULL,
  reason_original text,
  minerals text NOT NULL DEFAULT 'all',
  reopens_at timestamptz,                -- registry's date. Never proof that ground is open.
  area_ha double precision,
  geom geometry(MultiPolygon, 4326),
  fingerprint text NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS ground_status_current ON core.ground_status (dataset, official_id) WHERE valid_to IS NULL;
CREATE INDEX IF NOT EXISTS ground_status_geom ON core.ground_status USING gist (geom) WHERE valid_to IS NULL;

CREATE TABLE IF NOT EXISTS core.changes (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  tenure_id bigint NOT NULL REFERENCES core.tenures,
  run_id bigint NOT NULL REFERENCES core.ingestion_runs,
  observed_at timestamptz NOT NULL,
  kind text NOT NULL CHECK (kind IN ('new','renewed','transferred','boundary_changed','status_changed','other','no_longer_listed','relisted')),
  old jsonb,
  new jsonb
);
CREATE INDEX IF NOT EXISTS changes_tenure ON core.changes (tenure_id);

CREATE TABLE IF NOT EXISTS core.geometry_repairs (
  run_id bigint NOT NULL REFERENCES core.ingestion_runs,
  official_id text NOT NULL,
  problem text NOT NULL
);

-- Reads the text dates some registries publish; returns null for anything else.
CREATE OR REPLACE FUNCTION core.text_date(t text) RETURNS date LANGUAGE sql IMMUTABLE AS
$$ SELECT CASE WHEN t ~ '^\d{4}[-/](0[1-9]|1[0-2])[-/](0[1-9]|[12]\d|3[01])' THEN to_date(replace(left(t, 10), '/', '-'), 'YYYY-MM-DD') END $$;

CREATE OR REPLACE VIEW core.current_tenures AS
SELECT t.jurisdiction, t.dataset, t.official_id, t.first_seen, v.*
FROM core.tenures t JOIN core.tenure_versions v ON v.tenure_id = t.id AND v.valid_to IS NULL
WHERE t.unlisted_at IS NULL;

CREATE OR REPLACE VIEW core.current_ground AS
SELECT * FROM core.ground_status WHERE valid_to IS NULL;

-- Restricted areas cut into small pieces, so "is this parcel restricted?" is quick.
-- Some registry shapes hold millions of points. Refresh after publishing: python -m loader refresh
CREATE MATERIALIZED VIEW IF NOT EXISTS core.restricted_pieces AS
SELECT g.id AS ground_id, g.jurisdiction, g.dataset, g.reason, g.minerals, ST_Subdivide(d.geom, 128) AS geom
FROM core.ground_status g, ST_Dump(g.geom) d
WHERE g.valid_to IS NULL AND g.status = 'restricted' AND g.dataset NOT IN ('on_grid', 'qc_available_land')
WITH NO DATA;
CREATE INDEX IF NOT EXISTS restricted_pieces_geom ON core.restricted_pieces USING gist (geom);

-- One slim row per current tenure, so filtering and random sampling don't read the full 1.6 GB table.
-- The loader refreshes it after every load or publish.
CREATE MATERIALIZED VIEW IF NOT EXISTS core.tenure_index AS
SELECT id, jurisdiction, dataset, official_id, name, type, mineral, status, issue_date, due_date, area_ha, holders_original AS holders FROM core.current_tenures;
CREATE UNIQUE INDEX IF NOT EXISTS tenure_index_id ON core.tenure_index (id);
