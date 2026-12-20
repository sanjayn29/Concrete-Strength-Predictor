"""Smoke tests that run the Streamlit script headlessly."""
from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    return at


def _set_percent(at, cda, fibre):
    from src import calculations as calc
    for k, v in calc.experimental_mix(cda, fibre).items():
        at.session_state[f"q_{k}"] = float(v)
    at.session_state["cda_input"] = at.session_state["cda_slider"] = cda
    at.session_state["fibre_input"] = at.session_state["fibre_slider"] = fibre


def _predict(at):
    at.button(key="predict_btn").click().run()
    assert not at.exception
    return " ".join(m.value for m in at.markdown)


def test_app_default_prediction():
    html = _predict(_app())
    assert "30.12" in html and "18.12" in html


def test_app_unsupported_combo():
    at = _app()
    _set_percent(at, 15.0, 1.0)
    _predict(at)
    assert any("Unsupported" in w.value for w in at.warning)


def test_app_fibre_estimate_label():
    at = _app()
    _set_percent(at, 10.0, 1.0)
    html = _predict(at)
    assert "28.67" in html and "Not Experimentally Validated" in html


def test_edited_quantities_inside_design_predict():
    """Typing CDA 63.75 / cement 361.25 is the tested 15% CDA mix."""
    at = _app()
    at.session_state["q_cda_kg"] = 63.75
    at.session_state["q_cement"] = 361.25
    html = _predict(at)
    assert "27.46" in html and "16.67" in html


def test_edited_water_outside_design_no_prediction():
    at = _app()
    at.session_state["q_water"] = 200.0
    html = _predict(at)
    assert any("outside the experimental design" in w.value for w in at.warning)
    assert "N/mm² (MPa)" not in html


def test_negative_quantity_rejected():
    at = _app()
    at.session_state["q_fine_aggregate"] = -5.0
    _predict(at)
    assert any("cannot be negative" in e.value for e in at.error)
