from datetime import date

START = date(2020,1,1)
LENGTH = ( 365 * 5 ) + 2 # +2 is for leap years

SYMBOLS = [
    "AAPL",
    "AMZN",
    "GOOGL",
    "META",
    "NFLX",
    "COST",
    "KO",
    "NVDA",
    "TSLA",
]

COLUMNS = [
    # Basic
    "symbol", "date", "sector",

    # Prices
    "open", "dayHigh", "dayLow", "currentPrice", "originalPrice",

    # Unused
    # "shortName", "longName", "quoteType", "currency", "exchange", "country", "industry", "volume",

    # Errors
    "errors",

    # Detect
    "flags",

    # Original (for imputor checking)
    "og_open", "og_dayHigh", "og_dayLow", "og_currentPrice", "og_originalPrice",
]

FIELDS = [
    "open",
    "dayHigh",
    "dayLow",
    "currentPrice",
]