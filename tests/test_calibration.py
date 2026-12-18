import numpy as np
import pytest

from mm.calibration import generate_fills, estimate_A_k


def test_recovers_true_parameters_with_lots_of_data():
    deltas, fills = generate_fills(10, 200_000, seed=0, A=140.0, k=1.5)
    A_hat, k_hat = estimate_A_k(deltas, fills, 200_000)
    assert A_hat == pytest.approx(140.0, rel=0.02)
    assert k_hat == pytest.approx(1.5, rel=0.02)


def test_same_seed_gives_same_data():
    _, fills_1 = generate_fills(5, 1_000, seed=7)
    _, fills_2 = generate_fills(5, 1_000, seed=7)
    assert np.array_equal(fills_1, fills_2)


def test_refuses_when_too_few_distances_have_fills():
    deltas = np.array([0.0, 1.0, 2.0])
    with pytest.raises(ValueError):
        estimate_A_k(deltas, np.array([5, 0, 0]), n_trials=100)
