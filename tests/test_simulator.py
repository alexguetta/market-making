import numpy as np
import pytest

from mm.simulator import fill_probability, simulate
from mm.strategies import symmetric


def bid_only(delta):
    def strategy(S, inv, t):
        return delta, 50.0
    return strategy


def test_no_volatility_and_no_orders_gives_zero_pnl():
    result = simulate(symmetric(1.5), 100, seed=0, sigma=0.0, A=0.0)
    assert np.all(result.PnL == 0)
    assert np.all(result.S == 100.0)


@pytest.mark.parametrize("delta", [0.5, 1.0, 2.0])
def test_fill_rate_matches_formula(delta):
    result = simulate(bid_only(delta), 2000, seed=1, sigma=0.0)
    buys = np.diff(result.inv, axis=0)
    assert np.all(buys >= 0)
    expected = fill_probability(delta, A=140.0, k=1.5, dt=0.005)
    assert buys.mean() == pytest.approx(expected, abs=0.005)


def test_same_seed_gives_identical_results():
    first = simulate(symmetric(1.5), 200, seed=5)
    second = simulate(symmetric(1.5), 200, seed=5)
    for name in ["S", "inv", "cash", "PnL", "p_b", "p_a"]:
        assert np.array_equal(getattr(first, name), getattr(second, name))


def test_different_seed_gives_different_results():
    first = simulate(symmetric(1.5), 200, seed=5)
    second = simulate(symmetric(1.5), 200, seed=6)
    assert not np.array_equal(first.PnL, second.PnL)


def test_price_is_a_random_walk_with_the_right_volatility():
    result = simulate(symmetric(1.5), 20_000, seed=2, A=0.0)
    S_T = result.S[-1]
    assert S_T.mean() == pytest.approx(100.0, abs=0.05)
    assert S_T.std() == pytest.approx(2.0 * np.sqrt(1.0), rel=0.02)


def test_each_fill_earns_the_half_spread_when_the_price_is_fixed():
    # constant price: every fill earns exactly delta
    delta = 0.75
    result = simulate(symmetric(2 * delta), 300, seed=3, sigma=0.0)
    fills = result.PnL[-1] / delta
    assert np.allclose(fills, np.round(fills))
    assert np.all(fills >= 0)


def test_pnl_is_cash_plus_marked_inventory():
    result = simulate(symmetric(1.5), 100, seed=4)
    assert np.allclose(result.PnL, result.cash + result.inv * result.S)


def test_exact_fill_probability_is_below_the_linear_approximation():
    deltas = np.linspace(-1.0, 3.0, 9)
    exact = fill_probability(deltas, 140.0, 1.5, 0.005)
    linear = fill_probability(deltas, 140.0, 1.5, 0.005, linear=True)
    assert np.all((exact > 0) & (exact < 1))
    assert np.all(exact < linear)
    assert np.allclose(linear, 140.0 * np.exp(-1.5 * deltas) * 0.005)
