"""Chooses the quiet, normal and volatile day from BTCUSDT daily candles."""

import numpy as np

from mm.realdata import BASE_URL, DATA_DIR, download, read_csv_maybe_header

MONTHS = ["2026-09", "2026-10", "2026-11"]

dates, ranges = [], []
for month in MONTHS:
    name = f"BTCUSDT-1d-{month}.zip"
    path = download(f"{BASE_URL}/monthly/klines/BTCUSDT/1d/{name}",
                    DATA_DIR / "klines" / name)
    # columns: open time, open, high, low, ...
    df = read_csv_maybe_header(path, usecols=[0, 1, 2, 3])
    open_us = df[0].to_numpy(dtype=np.int64)
    if open_us.max() < 100_000_000_000_000:
        open_us = open_us * 1000
    dates += [str(d) for d in open_us.astype("datetime64[us]").astype("datetime64[D]")]
    ranges += list((df[2] - df[3]) / df[1])

ranges = np.array(ranges)
order = np.argsort(ranges, kind="stable")
chosen = {
    "quiet": order[0],
    "normal": order[len(order) // 2],
    "volatile": order[-1],
}

print(f"{len(ranges)} days, relative range (high - low) / open:")
print(f"  min {ranges.min():.4f}, median {np.median(ranges):.4f}, max {ranges.max():.4f}")
for label, i in chosen.items():
    print(f"{label:>9}: {dates[i]}  range {ranges[i]:.4f}")
