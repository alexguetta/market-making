import numpy as np
import pytest

from mm.calibration import estimate_jump
from mm.simulator import simulate
from mm.strategies import avellaneda_stoikov, with_jump_correction

STRATEGY = avellaneda_stoikov(gamma=0.1, sigma=2.0, k=1.5, T=1.0)


def test_correction_with_zero_jump_is_identical():
    original = simulate(STRATEGY, 500, seed=3)
    corrected = simulate(with_jump_correction(STRATEGY, 0.0), 500, seed=3)
    assert np.array_equal(original.PnL, corrected.PnL)


def test_price_moves_against_every_fill():
    result = simulate(STRATEGY, 50, seed=1, sigma=0.0, jump=0.3)
    dS = np.diff(result.S, axis=0)
    d_inv = np.diff(result.inv, axis=0)
    assert np.allclose(dS, -0.3 * d_inv)


def test_estimate_is_exact_without_noise():
    result = simulate(STRATEGY, 50, seed=1, sigma=0.0, jump=0.3)
    jump_hat, std_err = estimate_jump(result.S, result.inv)
    assert jump_hat == pytest.approx(0.3)
    assert std_err == pytest.approx(0.0, abs=1e-12)


def test_estimate_recovers_jump_with_noise():
    result = simulate(STRATEGY, 300, seed=2, jump=0.2)
    jump_hat, std_err = estimate_jump(result.S, result.inv)
    assert abs(jump_hat - 0.2) < 4 * std_err


def test_estimate_refuses_without_fills():
    result = simulate(STRATEGY, 10, seed=0, A=0.0)
    with pytest.raises(ValueError):
        estimate_jump(result.S, result.inv)
