import numpy as np
import pytest

from mm.simulator import simulate
from mm.strategies import avellaneda_stoikov, symmetric

AS = avellaneda_stoikov(gamma=0.1, sigma=2.0, k=1.5, T=1.0)


def test_symmetric_quotes_half_the_spread_on_each_side():
    assert symmetric(1.5)(100.0, 3, 0.2) == (0.75, 0.75)


@pytest.mark.parametrize("inv, expected_b, expected_a", [
    (0, 0.845, 0.845),
    (2, 1.645, 0.045),
    (3, 2.045, -0.355),   # the ask crosses the mid-price
])
def test_avellaneda_stoikov_quotes_at_the_start(inv, expected_b, expected_a):
    delta_b, delta_a = AS(100.0, inv, 0.0)
    assert delta_b == pytest.approx(expected_b, abs=1e-3)
    assert delta_a == pytest.approx(expected_a, abs=1e-3)


@pytest.mark.parametrize("inv", [-3, -1, 1, 3])
def test_quotes_lean_against_the_inventory(inv):
    S = 100.0
    delta_b, delta_a = AS(S, inv, 0.3)
    centre = ((S - delta_b) + (S + delta_a)) / 2
    if inv > 0:
        assert centre < S
    else:
        assert centre > S


def test_spread_narrows_to_the_base_spread_at_the_end():
    delta_b, delta_a = AS(100.0, 0, 1.0)
    assert delta_b + delta_a == pytest.approx(20 * np.log(1 + 0.1 / 1.5))


def test_small_gamma_gives_the_risk_neutral_spread():
    delta_b, delta_a = avellaneda_stoikov(1e-8, 2.0, 1.5, 1.0)(100.0, 5, 0.0)
    assert delta_b + delta_a == pytest.approx(2 / 1.5, rel=1e-6)
    assert delta_b == pytest.approx(delta_a, abs=1e-6)


def test_inventory_aware_quoting_reduces_risk():
    as_result = simulate(AS, 2000, seed=11)
    spread = np.mean(as_result.p_a - as_result.p_b)
    sym_result = simulate(symmetric(spread), 2000, seed=11)

    assert as_result.PnL[-1].std() < 0.7 * sym_result.PnL[-1].std()
    assert as_result.inv[-1].std() < 0.5 * sym_result.inv[-1].std()
    assert as_result.PnL[-1].mean() < sym_result.PnL[-1].mean()
