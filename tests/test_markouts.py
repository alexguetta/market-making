import numpy as np
import pytest

from mm.calibration import jump_ratio, simulator_jump
from mm.markouts import markouts, mid_asof, realized_spreads, true_half_spread
from mm.realdata import load_agg_trades, merge_same_time
from mm.stats import block_bootstrap_mean_ci

S = 1_000_000  # one second in microseconds


def trades(rows):
    # rows of (seconds, price, sign)
    t, p, s = zip(*rows)
    return {"time_us": (np.array(t) * S).astype(np.int64), "price": np.array(p, dtype=float),
            "qty": np.ones(len(t)), "sign": np.array(s, dtype=np.int8)}


# mid 100 before the buy at t = 2, mid 101 after it
JUMP_UP = trades([(0, 100.5, 1), (0.5, 99.5, -1), (2, 100.5, 1),
                  (3, 101.5, 1), (3.5, 100.5, -1)])


def test_markout_sign_and_size():
    m, h, valid = markouts(JUMP_UP, [5])
    assert valid[2]
    assert m[2, 0] == pytest.approx(100.0)
    assert h[2] == pytest.approx(50.0)


def test_mid_does_not_look_into_the_future():
    later = {k: v.copy() for k, v in JUMP_UP.items()}
    later["price"][3:] = [200.0, 150.0]
    args = lambda tr: (tr["time_us"], tr["price"], tr["sign"], [2 * S])
    assert mid_asof(*args(JUMP_UP))[0] == mid_asof(*args(later))[0]


def test_trade_at_the_query_time_is_not_used():
    mid, valid = mid_asof(JUMP_UP["time_us"], JUMP_UP["price"], JUMP_UP["sign"], [3 * S])
    assert valid[0]
    assert mid[0] == pytest.approx((100.5 + 99.5) / 2)


@pytest.mark.parametrize("header", [False, True])
def test_milliseconds_and_microseconds_give_the_same_times(tmp_path, header):
    loaded = []
    for unit, factor in [("ms", 1_000), ("us", 1_000_000)]:
        path = tmp_path / f"{unit}.csv"
        lines = ["agg_trade_id,price,quantity,first_trade_id,last_trade_id,"
                 "transact_time,is_buyer_maker,is_best_match"] if header else []
        for i, (sec, buyer_maker) in enumerate([(1_790_000_000, "True"),
                                                (1_790_000_001, "False")]):
            lines.append(f"{i},100.0,1.0,{i},{i},{sec * factor},{buyer_maker},True")
        path.write_text("\n".join(lines) + "\n")
        loaded.append(load_agg_trades(path))
    assert np.array_equal(loaded[0]["time_us"], loaded[1]["time_us"])
    assert loaded[0]["time_us"][0] == 1_790_000_000 * S
    assert list(loaded[0]["sign"]) == [-1, 1]


def test_merge_same_time_and_side():
    raw = {"time_us": np.array([5, 5, 5, 9]), "price": np.array([10.0, 12.0, 11.0, 10.0]),
           "qty": np.array([1.0, 3.0, 2.0, 1.0]), "sign": np.array([1, 1, -1, 1], dtype=np.int8)}
    merged = merge_same_time(raw)
    assert len(merged["time_us"]) == 3
    row = np.flatnonzero((merged["time_us"] == 5) & (merged["sign"] == 1))[0]
    assert merged["qty"][row] == 4.0
    assert merged["price"][row] == pytest.approx((10 * 1 + 12 * 3) / 4)


def test_block_bootstrap():
    values = np.full(500, 2.5)
    blocks = np.arange(500) // 10
    assert np.allclose(block_bootstrap_mean_ci(values, blocks, 200, seed=0), 2.5)

    noisy = np.random.default_rng(0).normal(size=500)
    first = block_bootstrap_mean_ci(noisy, blocks, 200, seed=3)
    assert np.array_equal(first, block_bootstrap_mean_ci(noisy, blocks, 200, seed=3))


def test_jump_ratio_round_trip():
    ratio = jump_ratio(2.2, 1.8, 0.67)
    jump = simulator_jump(ratio, 2.0, 0.0117)
    assert jump_ratio(jump, 2.0, 0.0117) == pytest.approx(ratio)
    assert simulator_jump(ratio, 1.8, 0.67) == pytest.approx(2.2)


def test_true_half_spread_uses_close_opposite_trades_only():
    tr = trades([(0, 100.5, 1), (0.005, 99.5, -1),   # 5 ms apart: half-spread 0.5
                 (1, 101.0, 1), (1.005, 101.0, -1),  # same price: the book moved
                 (2, 103.0, 1), (2.5, 99.0, -1)])    # 500 ms apart
    half, n_pairs = true_half_spread(tr)
    assert n_pairs == 1
    assert half == pytest.approx(0.5 / 100 * 1e4)


def test_realized_spread_does_not_need_the_mid_at_the_trade():
    r, valid = realized_spreads(JUMP_UP, [5])
    assert valid[2]
    assert r[2, 0] == pytest.approx((100.5 - 101.0) / 100.5 * 1e4)
