import os, time, requests, psycopg2
from datetime import datetime, timezone

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "crypto")
DB_USER = os.getenv("DB_USER", "app")
DB_PASSWORD = os.getenv("DB_PASSWORD", "app_password")
SYMBOLS = [s.strip() for s in os.getenv("SYMBOLS", "BTCUSDT").split(",")]
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "10"))
SOURCE = os.getenv("SOURCE", "binance")

conn = psycopg2.connect(
    host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD
)
conn.autocommit = True

def binance_price(symbol_pair: str) -> float:
    # Example: symbol_pair = "BTCUSDT"
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol_pair}"
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    return float(r.json()["price"])

def normalize_symbol(symbol_pair: str) -> str:
    # e.g., BTCUSDT -> BTC ; ETHUSDT -> ETH
    if symbol_pair.endswith("USDT"):
        return symbol_pair[:-4]
    return symbol_pair

def upsert_latest(cur, symbol: str, price: float, ts):
    cur.execute(
        """
        INSERT INTO public.latest_prices(symbol, price_usd, source, quote_ts)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (symbol)
        DO UPDATE SET price_usd=EXCLUDED.price_usd,
                      source=EXCLUDED.source,
                      quote_ts=EXCLUDED.quote_ts;
        """,
        (symbol, price, SOURCE, ts),
    )

def insert_tick(cur, symbol: str, price: float, ts):
    cur.execute(
        """
        INSERT INTO public.crypto_ticks(symbol, price_usd, source, quote_ts)
        VALUES (%s, %s, %s, %s);
        """,
        (symbol, price, SOURCE, ts),
    )

with conn.cursor() as cur:
    while True:
        now = datetime.now(timezone.utc)
        for pair in SYMBOLS:
            try:
                price = binance_price(pair)
                symbol = normalize_symbol(pair)

                insert_tick(cur, symbol, price, now)
                upsert_latest(cur, symbol, price, now)

                print(f"[{now.isoformat()}] {symbol} = {price}")
            except Exception as e:
                print(f"Error for {pair}: {e}")
        time.sleep(POLL_SECONDS)
