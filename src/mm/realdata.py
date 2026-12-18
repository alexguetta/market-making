"""Real trades from Binance: download, load and merge aggregated trades."""

import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

# chosen by experiments/choose_days.py
DAYS = {"quiet": "2026-09-12", "normal": "2026-10-21", "volatile": "2026-11-21"}
SYMBOLS = ["BTCUSDT", "WLDUSDT"]
MAKER_FEE_BPS = 1.1  # Binance spot, VIP 9 maker, without BNB discount (checked 2026-12-18)
DATA_DIR = Path(__file__).resolve().parents[2] / "data"
BASE_URL = "https://data.binance.vision/data/spot"


def download(url, path):
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        urllib.request.urlretrieve(url, tmp)
        tmp.rename(path)
    return path


def download_day(symbol, date, data_dir=DATA_DIR):
    name = f"{symbol}-aggTrades-{date}.zip"
    url = f"{BASE_URL}/daily/aggTrades/{symbol}/{name}"
    return download(url, Path(data_dir) / "aggTrades" / symbol / name)


def read_csv_maybe_header(path, usecols):
    first = pd.read_csv(path, header=None, nrows=1).iloc[0, 0]
    try:
        float(first)
        skip = 0
    except ValueError:
        skip = 1
    return pd.read_csv(path, header=None, skiprows=skip, usecols=usecols)


def to_microseconds(times):
    times = np.asarray(times, dtype=np.int64)
    if times.max() > 100_000_000_000_000:
        return times
    return times * 1000  # milliseconds


def load_agg_trades(path):
    # columns: id, price, qty, first id, last id, time, buyer is maker, best match
    df = read_csv_maybe_header(path, usecols=[1, 2, 5, 6])
    time_us = to_microseconds(df[5].to_numpy())
    buyer_is_maker = df[6].astype(str).str.lower().isin(["true", "1"]).to_numpy()

    order = np.argsort(time_us, kind="stable")
    return {
        "time_us": time_us[order],
        "price": df[1].to_numpy(dtype=float)[order],
        "qty": df[2].to_numpy(dtype=float)[order],
        "sign": np.where(buyer_is_maker, -1, 1).astype(np.int8)[order],
    }


def merge_same_time(trades):
    keys = np.stack([trades["time_us"], trades["sign"].astype(np.int64)], axis=1)
    unique, idx = np.unique(keys, axis=0, return_inverse=True)
    idx = idx.ravel()
    qty = np.bincount(idx, weights=trades["qty"])
    notional = np.bincount(idx, weights=trades["price"] * trades["qty"])
    return {
        "time_us": unique[:, 0],
        "price": notional / qty,
        "qty": qty,
        "sign": unique[:, 1].astype(np.int8),
    }
