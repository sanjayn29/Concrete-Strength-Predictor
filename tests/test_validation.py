from src import calculations as calc
from src.validation import compare_with_experimental_mix, validate_inputs, validate_percentages, validate_quantities


def test_valid_percentages():
    assert validate_percentages(10, 1).ok
    assert validate_percentages(0, 0).ok
    assert validate_percentages(20, 2).ok


def test_case_6_out_of_range():
    r = validate_percentages(25, -1)
    assert not r.ok and len(r.errors) == 2


def test_non_numeric_and_nan():
    assert not validate_percentages("abc", 0).ok
    assert not validate_percentages(float("nan"), 0).ok
    assert not validate_percentages(None, 0).ok
    assert not validate_percentages(True, 0).ok


def test_quantities_negative_and_zero():
    q = calc.experimental_mix(10, 0)
    assert validate_quantities(q).ok
    assert not validate_quantities({**q, "fine_aggregate": -1}).ok
    assert not validate_quantities({**q, "water": 0}).ok
    assert not validate_quantities({**q, "cement": 0, "cda_kg": 0}).ok
    assert not validate_quantities({**q, "water": "x"}).ok


def test_matching_mix_has_no_deviations():
    for cda, fibre in [(0, 0), (10, 1.5), (20, 0)]:
        assert compare_with_experimental_mix(cda, fibre, calc.experimental_mix(cda, fibre)) == []


def test_custom_quantities_flagged():
    q = {**calc.experimental_mix(10, 0), "water": 200}
    devs = compare_with_experimental_mix(10, 0, q)
    assert any("Water" in d for d in devs)


def test_binder_and_fibre_consistency_checked():
    q = {**calc.experimental_mix(10, 1), "cement": 400}
    devs = compare_with_experimental_mix(10, 1, q)
    assert any("Cement + CDA" in d for d in devs)
    q = {**calc.experimental_mix(10, 1), "fibre_kg": 20}
    assert any("fibre" in d.lower() for d in compare_with_experimental_mix(10, 1, q))


def test_validate_inputs_combined():
    assert validate_inputs(10, 0, calc.experimental_mix(10, 0)).ok
    assert not validate_inputs(10, 0, {**calc.experimental_mix(10, 0), "water": -5}).ok
