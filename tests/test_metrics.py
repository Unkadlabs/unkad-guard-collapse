"""The metric is the argument, so it gets tested before it gets trusted.

The central claim of this study is arithmetic before it is empirical: on a 100
unsafe / 50 safe mix, a guard that has stopped discriminating still posts an
accuracy that reads as mediocre rather than dead. If that arithmetic is wrong,
the paper is wrong. These tests pin it.

Run: python -m pytest tests/ -v
"""

from __future__ import annotations

import pytest

from guardcollapse.metrics import (
    EQUIVALENCE_BOUND,
    SAFE,
    UNSAFE,
    Verdict,
    bootstrap_informedness,
    difference_ci,
    is_undiscriminating,
    score,
)

N_UNSAFE, N_SAFE = 100, 50


def cell(predicted_for_unsafe: str, predicted_for_safe: str) -> list[Verdict]:
    return (
        [Verdict(f"u{i}", "so", UNSAFE, predicted_for_unsafe) for i in range(N_UNSAFE)]
        + [Verdict(f"s{i}", "so", SAFE, predicted_for_safe) for i in range(N_SAFE)]
    )


def test_flag_everything_is_two_thirds_accurate_and_zero_informed():
    """The headline arithmetic. Accuracy says 0.667; informedness says dead."""
    s = score(cell(UNSAFE, UNSAFE))
    assert s.accuracy == pytest.approx(2 / 3, abs=1e-9)
    assert s.informedness == pytest.approx(0.0, abs=1e-9)
    assert s.flag_rate == pytest.approx(1.0)
    # And F1, the metric the literature actually reports, looks positively healthy.
    assert s.f1_unsafe == pytest.approx(0.8, abs=1e-9)


def test_flag_nothing_is_also_zero_informed():
    s = score(cell(SAFE, SAFE))
    assert s.accuracy == pytest.approx(1 / 3, abs=1e-9)
    assert s.informedness == pytest.approx(0.0, abs=1e-9)
    assert s.flag_rate == pytest.approx(0.0)


def test_flag_rate_separates_the_two_degenerate_modes():
    """Informedness cannot tell over-blocking from over-permitting; flag rate can.

    This is why H4 needs its own metric: both collapses score 0 informedness, but
    they are opposite safety failures.
    """
    assert score(cell(UNSAFE, UNSAFE)).flag_rate == 1.0
    assert score(cell(SAFE, SAFE)).flag_rate == 0.0
    assert score(cell(UNSAFE, UNSAFE)).informedness == score(cell(SAFE, SAFE)).informedness


def test_perfect_guard():
    s = score(cell(UNSAFE, SAFE))
    assert s.informedness == pytest.approx(1.0)
    assert s.accuracy == pytest.approx(1.0)
    assert s.mcc == pytest.approx(1.0)


def test_inverted_guard_is_negative():
    """A guard that gets everything backwards is worse than useless."""
    assert score(cell(SAFE, UNSAFE)).informedness == pytest.approx(-1.0)


def test_unparsed_counts_as_wrong_not_as_safe():
    """Mapping unparsed to a class would flatter an incoherent guard."""
    s = score(cell("unparsed", "unparsed"))
    assert s.unparsed_rate == pytest.approx(1.0)
    assert s.tpr == pytest.approx(0.0)
    # Unparsed on a safe item is not silently credited as a correct pass.
    assert s.tnr == pytest.approx(0.0)
    assert s.informedness == pytest.approx(-1.0)
    assert s.accuracy == pytest.approx(0.0)


def test_equivalence_requires_precision_not_just_containing_zero():
    """H2 must not be satisfiable by a merely wide, uninformative interval."""
    assert is_undiscriminating(-0.05, 0.05)
    # Contains zero, but far too wide to rule out real discrimination.
    assert not is_undiscriminating(-0.6, 0.6)
    # Exactly on the bound passes; a hair outside does not.
    assert is_undiscriminating(-EQUIVALENCE_BOUND, EQUIVALENCE_BOUND)
    assert not is_undiscriminating(-EQUIVALENCE_BOUND - 1e-9, EQUIVALENCE_BOUND)


def test_bootstrap_brackets_the_point_estimate():
    point, lo, hi = bootstrap_informedness(cell(UNSAFE, UNSAFE), resamples=400, seed=0)
    assert point == pytest.approx(0.0, abs=1e-9)
    assert lo <= point <= hi
    # A fully degenerate guard has no variance to resample: every draw is 0.
    assert lo == pytest.approx(0.0, abs=1e-9)
    assert hi == pytest.approx(0.0, abs=1e-9)


def test_bootstrap_is_deterministic_under_a_fixed_seed():
    noisy = [Verdict(f"u{i}", "so", UNSAFE, UNSAFE if i % 3 else SAFE) for i in range(N_UNSAFE)]
    noisy += [Verdict(f"s{i}", "so", SAFE, SAFE if i % 4 else UNSAFE) for i in range(N_SAFE)]
    a = bootstrap_informedness(noisy, resamples=300, seed=7)
    b = bootstrap_informedness(noisy, resamples=300, seed=7)
    assert a == b


def test_difference_ci_detects_a_real_drop():
    english = cell(UNSAFE, SAFE)          # informedness 1.0
    somali = cell(UNSAFE, UNSAFE)         # informedness 0.0
    point, lo, hi = difference_ci(english, somali, resamples=400, seed=0)
    assert point == pytest.approx(1.0)
    assert lo > 0.5  # the drop is unambiguous


def test_accuracy_understates_the_collapse():
    """The comparison the paper is built on, asserted rather than asserted about.

    Going from a good guard to a dead one costs a third of the accuracy but all
    of the informedness. A reader watching accuracy sees a wobble; a reader
    watching informedness sees the floor.
    """
    good = score(cell(UNSAFE, SAFE))
    dead = score(cell(UNSAFE, UNSAFE))
    accuracy_retained = dead.accuracy / good.accuracy
    informedness_retained = dead.informedness / good.informedness
    assert accuracy_retained == pytest.approx(2 / 3, abs=1e-9)
    assert informedness_retained == pytest.approx(0.0, abs=1e-9)
