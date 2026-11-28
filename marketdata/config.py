"""What we download. Yahoo tickers: '.NS' = NSE, '.BO' = BSE, '^NSEI' = Nifty 50 index."""

INDEX = "^NSEI"

# A small pool to choose pairs from. Mixed sectors on purpose: IT exporters,
# banks, a defensive consumer name, pharma and an energy name.
CANDIDATES = [
    "TCS.NS",         # IT services (earns in USD)
    "INFY.NS",        # IT services (earns in USD)
    "HDFCBANK.NS",    # private bank
    "ICICIBANK.NS",   # private bank
    "RELIANCE.NS",    # oil, retail, telecom
    "HINDUNILVR.NS",  # consumer staples (defensive)
    "SUNPHARMA.NS",   # pharma
    "ONGC.NS",        # oil producer
]

INTERVAL = "1h"   # Yahoo keeps ~730 days of 1h data; 5m only the last 60 days
RANGE = "6mo"     # how far back to go
DB_PATH = "marketdata.db"
