import math

import pytest

from src.predictor import (
    ESTIMATED, INTERPOLATED, MEASURED, STATUS_INVALID, STATUS_UNSUPPORTED, UNAVAILABLE, StrengthPredictor,
)
from src import calculations as calc
from src import data_loader


@pytest.fixture(scope="module")
def p():
    return StrengthPredictor()


def test_case_1_conventional_concrete(p):
    r = p.predict(0, 0)
    assert r.ok and r.kind_7 == r.kind_28 == MEASURED
    assert r.strength_7 == pytest.approx(19.81)
    assert r.strength_28 == pytest.approx(32.67)


def test_case_2_cda_10(p):
    r = p.predict(10, 0)
    mix = calc.experimental_mix(10, 0)
    assert mix["cement"] == pytest.approx(382.5) and mix["cda_kg"] == pytest.approx(42.5)
    assert r.strength_7 == pytest.approx(18.12)
    assert r.strength_28 == pytest.approx(30.12)
    assert r.kind_28 == MEASURED


def test_case_3_cda_10_fibre_1(p):
    r = p.predict(10, 1)
    mix = calc.experimental_mix(10, 1)
    assert mix["fibre_kg"] == pytest.approx(15.30)
    assert r.strength_28 == pytest.approx(28.67) and r.kind_28 == MEASURED
    assert r.strength_7 == pytest.approx(17.25, abs=0.01) and r.kind_7 == ESTIMATED
    assert any("Not Experimentally Validated" in n for n in r.notes)


def test_case_3_estimate_disabled(p):
    r = p.predict(10, 1, estimate_7_day=False)
    assert r.strength_7 is None and r.kind_7 == UNAVAILABLE
    assert r.strength_28 == pytest.approx(28.67)


def test_case_4_intermediate_cda(p):
    r = p.predict(7.5, 0)
    assert r.kind_7 == r.kind_28 == INTERPOLATED
    assert r.strength_7 == pytest.approx(18.18, abs=0.01)
    assert r.strength_28 == pytest.approx(29.73, abs=0.01)


def test_case_5_unsupported_combination(p):
    r = p.predict(15, 1)
    assert r.status == STATUS_UNSUPPORTED
    assert r.strength_7 is None and r.strength_28 is None
    assert "Unsupported" in r.messages[0]


def test_case_6_invalid_input(p):
    r = p.predict(25, -1)
    assert r.status == STATUS_INVALID
    assert r.strength_7 is None and r.strength_28 is None
    assert len(r.messages) == 2


@pytest.mark.parametrize("cda,fibre", [(-0.1, 0), (20.01, 0), (10, 2.01), ("x", 0), (math.nan, 0)])
def test_no_extrapolation_or_bad_values(p, cda, fibre):
    assert p.predict(cda, fibre).status == STATUS_INVALID


def test_every_table_value_is_returned_exactly(p):
    data = data_loader.load_datasets()
    for _, row in data["cda_strength"].iterrows():
        r = p.predict(row.cda_percent, 0)
        assert r.strength_7 == pytest.approx(row.strength_7_days)
        assert r.strength_28 == pytest.approx(row.strength_28_days)
    for _, row in data["fibre_strength"][data["fibre_strength"].fibre_percent > 0].iterrows():
        assert p.predict(10, row.fibre_percent).strength_28 == pytest.approx(row.strength_28_days)


def test_cross_series_reference_disclosed(p):
    r = p.predict(10, 0.25)
    assert r.kind_28 == INTERPOLATED
    assert r.strength_28 == pytest.approx((30.12 + 30.24) / 2)
    assert any("different experimental series" in n for n in r.notes)


def test_control_33_41_not_used_as_10_cda_anchor(p):
    assert p.fibre_28[0] == pytest.approx(30.12)
    assert 33.41 not in list(p.fibre_28)


def test_outputs_always_finite(p):
    for cda in [0, 2.5, 5, 12.3, 20]:
        r = p.predict(cda, 0)
        assert math.isfinite(r.strength_7) and math.isfinite(r.strength_28)
    for fibre in [0.1, 0.5, 0.75, 1.9, 2]:
        r = p.predict(10, fibre)
        assert math.isfinite(r.strength_7) and math.isfinite(r.strength_28)


def test_missing_7_day_stored_as_null():
    fib = data_loader.load_datasets()["fibre_strength"]
    assert fib["strength_7_days"].isna().all()


def test_regression_evaluation_runs():
    from src import evaluation
    m = evaluation.build_models()
    assert m["7"].n_samples == 5 and m["7"].features == ["cda_percent"]
    assert m["28"].n_samples == 10
    assert math.isfinite(m["28"].mae) and math.isfinite(m["28"].rmse)
