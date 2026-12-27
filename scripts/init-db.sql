-- Jan Setu · Database Init Script
-- Enables required PostgreSQL extensions (pgvector image doesn't bundle PostGIS)

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS pg_trgm;

DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS postgis;
EXCEPTION
    WHEN OTHERS THEN
        RAISE NOTICE 'postgis extension not installed in image; using lat/lon float columns';
END $$;
