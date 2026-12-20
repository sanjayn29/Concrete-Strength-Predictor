import math

import pytest

from src import calculations as calc
from src import data_loader


@pytest.mark.parametrize("pct,cda,cement", [
    (0, 0, 425), (5, 21.25, 403.75), (10, 42.5, 382.5), (15, 63.75, 361.25), (20, 85, 340),
])
def test_cda_and_cement_match_table_4_9(pct, cda, cement):
    assert calc.cda_quantity(pct) == pytest.approx(cda)
    assert calc.cement_quantity(pct) == pytest.approx(cement)


@pytest.mark.parametrize("pct,kg", [(0, 0), (0.5, 7.65), (1, 15.30), (1.5, 22.95), (2, 30.60)])
def test_fibre_quantity_matches_table_4_10(pct, kg):
    assert calc.fibre_quantity(pct) == pytest.approx(kg)


def test_formulas_reproduce_every_csv_mix_row():
    data = data_loader.load_datasets()
    for df in (data["cda_mix"], data["fibre_mix"]):
        for _, row in df.iterrows():
            mix = calc.experimental_mix(row.cda_percent, row.fibre_percent)
            for key in ("water", "cement", "fine_aggregate", "coarse_aggregate", "cda_kg", "fibre_kg"):
                assert mix[key] == pytest.approx(row[key]), (row.mix_id, key)


def test_water_binder_ratio_constant_and_water_cement_differs():
    assert calc.water_binder_ratio(191, 425, 0) == pytest.approx(0.4494, abs=1e-4)
    assert calc.water_binder_ratio(191, 382.5, 42.5) == pytest.approx(0.4494, abs=1e-4)
    assert calc.water_cement_ratio(191, 382.5) == pytest.approx(0.4993, abs=1e-4)


def test_ratio_division_by_zero_raises():
    with pytest.raises(ValueError):
        calc.water_binder_ratio(191, 0, 0)
    with pytest.raises(ValueError):
        calc.water_cement_ratio(191, 0)


def test_compressive_strength_from_load():
    assert calc.cube_area_mm2() == 22500
    assert calc.compressive_strength_from_load(675) == pytest.approx(30.0)
    with pytest.raises(ValueError):
        calc.compressive_strength_from_load(-1)


def test_average_strength():
    assert calc.average_strength([30, 31, 32]) == pytest.approx(31)
    with pytest.raises(ValueError):
        calc.average_strength([])


def test_strength_development():
    assert calc.strength_development_percent(19.81, 32.67) == pytest.approx((32.67 - 19.81) / 19.81 * 100)
    assert calc.strength_development_percent(None, 30) is None
    assert calc.strength_development_percent(0, 30) is None
    assert calc.strength_development_percent(float("nan"), 30) is None


def test_cement_reduction():
    kg, pct = calc.cement_reduction(382.5)
    assert kg == pytest.approx(42.5)
    assert pct == pytest.approx(10)


def test_non_numeric_rejected():
    with pytest.raises(ValueError):
        calc.cda_quantity("abc")
    with pytest.raises(ValueError):
        calc.fibre_quantity(math.inf)
