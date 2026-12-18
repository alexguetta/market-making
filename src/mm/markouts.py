"""Mid-price from trades, markouts and realized volatility."""

import numpy as np


def mid_asof(time_us, price, sign, query_us, max_age_us=None):
    # buys print at the ask, sells at the bid; only trades strictly before query_us
    query_us = np.asarray(query_us, dtype=np.int64)
    valid = np.ones(query_us.shape, dtype=bool)
    sides = []
    for s in (1, -1):
        t_side = time_us[sign == s]
        p_side = price[sign == s]
        if len(t_side) == 0:
            return np.full(query_us.shape, np.nan), np.zeros(query_us.shape, dtype=bool)
        j = np.searchsorted(t_side, query_us, side="left") - 1
        ok = j >= 0
        j = np.maximum(j, 0)
        if max_age_us is not None:
            ok &= query_us - t_side[j] <= max_age_us
        valid &= ok
        sides.append(p_side[j])

    mid = (sides[0] + sides[1]) / 2
    return np.where(valid, mid, np.nan), valid


def markouts(trades, horizons_s, max_age_us=None):
    t, p, s = trades["time_us"], trades["price"], trades["sign"]
    mid0, valid = mid_asof(t, p, s, t, max_age_us)

    m = np.empty((len(t), len(horizons_s)))
    for i, tau in enumerate(horizons_s):
        mid_tau, ok = mid_asof(t, p, s, t + int(round(tau * 1e6)), max_age_us)
        valid &= ok
        m[:, i] = s * (mid_tau - mid0) / mid0 * 1e4

    h = s * (p - mid0) / mid0 * 1e4
    return m, h, valid


def realized_sigma(trades, step_s=60):
    t, p, s = trades["time_us"], trades["price"], trades["sign"]
    step_us = step_s * 1_000_000
    start = -(-t[0] // step_us) * step_us  # first whole step
    grid = np.arange(start, t[-1] + 1, step_us)
    mid, valid = mid_asof(t, p, s, grid)

    both = valid[1:] & valid[:-1]
    changes = (mid[1:] - mid[:-1]) / mid[:-1] * 1e4
    return np.std(changes[both], ddof=1) / np.sqrt(step_s)


def true_half_spread(trades, max_gap_us=10_000):
    # a buy and a sell within max_gap_us of each other hit the two sides of the
    # same book. A pair at the same price is the book moving, not a zero spread.
    t, p, s = trades["time_us"], trades["price"], trades["sign"]
    close = (s[1:] != s[:-1]) & (np.diff(t) <= max_gap_us)
    buy = np.where(s[1:] == 1, p[1:], p[:-1])[close]
    sell = np.where(s[1:] == 1, p[:-1], p[1:])[close]
    keep = buy > sell
    return np.median((buy - sell)[keep] / (buy + sell)[keep] * 1e4), int(keep.sum())


def realized_spreads(trades, horizons_s, max_age_us=None):
    # what the passive side keeps after tau, without using the mid at the trade
    t, p, s = trades["time_us"], trades["price"], trades["sign"]
    r = np.empty((len(t), len(horizons_s)))
    valid = np.ones(len(t), dtype=bool)
    for i, tau in enumerate(horizons_s):
        mid_tau, ok = mid_asof(t, p, s, t + int(round(tau * 1e6)), max_age_us)
        valid &= ok
        r[:, i] = s * (p - mid_tau) / p * 1e4
    return r, valid
