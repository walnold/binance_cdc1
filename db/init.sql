-- app schema
CREATE TABLE IF NOT EXISTS public.crypto_ticks (
    tick_id BIGSERIAL PRIMARY KEY,
    symbol TEXT NOT NULL,
    price_usd NUMERIC(18,8) NOT NULL,
    source TEXT NOT NULL DEFAULT 'binance',
    quote_ts TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- a "current snapshot" table to demonstrate UPDATE CDC
CREATE TABLE IF NOT EXISTS public.latest_prices (
    symbol TEXT PRIMARY KEY,
    price_usd NUMERIC(18,8) NOT NULL,
    source TEXT NOT NULL,
    quote_ts TIMESTAMPTZ NOT NULL
);

-- Debezium user: needs LOGIN + REPLICATION + SELECT on tables
DO $$
BEGIN
   IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'debezium') THEN
      CREATE ROLE debezium WITH LOGIN REPLICATION PASSWORD 'dbz';
   END IF;
END$$;

GRANT CONNECT ON DATABASE crypto TO debezium;
GRANT USAGE ON SCHEMA public TO debezium;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO debezium;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO debezium;

-- Create a publication that Debezium can use (explicit = predictable)
DROP PUBLICATION IF EXISTS dbz_crypto_pub;
CREATE PUBLICATION dbz_crypto_pub
  FOR TABLE public.crypto_ticks, public.latest_prices;
