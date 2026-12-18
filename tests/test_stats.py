import numpy as np
import pytest

from mm.stats import mean_diff_ci, std_diff_ci


def test_mean_ci_is_the_normal_formula():
    rng = np.random.default_rng(0)
    a = rng.normal(5.0, 2.0, 1000)
    b = rng.normal(4.0, 2.0, 1000)
    d = a - b
    half_width = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
    low, high = mean_diff_ci(a, b)
    assert low == pytest.approx(d.mean() - half_width)
    assert high == pytest.approx(d.mean() + half_width)


def test_mean_ci_covers_the_true_difference_about_95_percent_of_the_time():
    rng = np.random.default_rng(1)
    covered = 0
    for _ in range(400):
        common = rng.normal(0.0, 3.0, 500)
        a = common + rng.normal(1.0, 1.0, 500)
        b = common + rng.normal(0.0, 1.0, 500)
        low, high = mean_diff_ci(a, b)
        covered += low <= 1.0 <= high
    assert 0.92 <= covered / 400 <= 0.98


def test_identical_samples_give_a_zero_width_interval():
    x = np.random.default_rng(2).normal(size=300)
    assert mean_diff_ci(x, x) == (0.0, 0.0)
    assert np.all(std_diff_ci(x, x, 200, seed=0) == 0.0)


def test_bootstrap_is_reproducible_with_the_same_seed():
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=500), rng.normal(size=500)
    assert np.array_equal(std_diff_ci(a, b, 300, seed=9), std_diff_ci(a, b, 300, seed=9))
    assert not np.array_equal(std_diff_ci(a, b, 300, seed=9), std_diff_ci(a, b, 300, seed=10))


def test_bootstrap_interval_contains_the_true_std_difference():
    z = np.random.default_rng(4).normal(size=5000)
    a, b = 2 * z, z + np.random.default_rng(5).normal(0.0, 0.1, 5000)
    true_diff = 2 - np.sqrt(1 + 0.1**2)
    low, high = std_diff_ci(a, b, 1000, seed=0)
    assert low < true_diff < high
    assert high - low < 0.1
