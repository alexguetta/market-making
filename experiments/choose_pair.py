"""Chooses the less liquid pair: enough trades, and a tick that keeps the spread wide."""

import numpy as np

from mm.realdata import DAYS, download_day, load_agg_trades, merge_same_time

CANDIDATES = ["LINKUSDT", "ADAUSDT", "AVAXUSDT", "PEPEUSDT", "DOGEUSDT", "XRPUSDT",
              "SOLUSDT", "SUIUSDT", "TRXUSDT", "SHIBUSDT", "BONKUSDT", "FLOKIUSDT",
              "ENAUSDT", "WLDUSDT", "1000SATSUSDT"]
MIN_TRADES = 100_000
MIN_TICK_BPS = 1.0  # the spread is at least one tick

day = DAYS["normal"]
print(f"Candidates on {day}")
print(f"{'pair':<14}{'trades':>9}{'price':>11}{'tick':>11}{'tick bps':>10}  passes")
for symbol in CANDIDATES:
    raw = load_agg_trades(download_day(symbol, day))
    steps = np.round(np.diff(np.unique(raw["price"])), 10)
    tick = steps[steps > 0].min()
    price = np.median(raw["price"])
    n = len(merge_same_time(raw)["time_us"])
    tick_bps = tick / price * 1e4
    passes = n >= MIN_TRADES and tick_bps >= MIN_TICK_BPS
    print(f"{symbol:<14}{n:>9,}{price:>11.4g}{tick:>11.4g}{tick_bps:>10.2f}  {'yes' if passes else ''}")
