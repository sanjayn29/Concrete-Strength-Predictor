"""Concrete Strength Predictor - single-page Streamlit dashboard.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src import calculations as calc
from src import charts, data_loader, evaluation
from src.predictor import (
    ESTIMATE_LABEL, ESTIMATED, INTERPOLATED, MEASURED, SUPPORTED_FIBRE_CDA, UNAVAILABLE, StrengthPredictor,
)
from src.validation import (
    CDA_MAX, CDA_MIN, FIBRE_MAX, FIBRE_MIN, QUANTITY_LABELS, compare_with_experimental_mix, validate_inputs,
)

DISCLAIMER = (
    "This application provides research-based strength estimates using limited experimental data. "
    "Predictions are intended for academic purposes and must not replace laboratory testing or "
    "professional structural engineering assessment."
)
DEFAULTS = {"cda": 10.0, "fibre": 0.0}

st.set_page_config(page_title="Concrete Strength Predictor", page_icon="🧱", layout="wide")

st.markdown(
    """
    <style>
    header[data-testid="stHeader"] {background: transparent;}
    .block-container {padding-top: 3rem; padding-bottom: 1rem; max-width: 1350px;}
    [data-testid="stVerticalBlock"] {gap: .55rem;}
    h4 {margin: 0 0 .2rem 0 !important; padding: 0 !important; color:#1e3a5f; font-size:1.02rem !important;}
    h5 {margin: .2rem 0 !important; padding: 0 !important; color:#1e3a5f;}
    .hero {display:flex; align-items:baseline; gap:.9rem; flex-wrap:wrap;}
    .hero h1 {color:#1e3a5f; margin:0; padding:0; font-size:1.65rem;}
    .hero .tag {color:#0f766e; font-weight:600; font-size:.95rem;}
    .sub {color:#5b6576; font-size:.9rem; margin:.1rem 0 .4rem;}
    .disclaimer {background:#fff8eb; border:1px solid #f5dfb3; color:#7a4f06; border-radius:8px;
                 padding:.35rem .7rem; font-size:.8rem; margin-bottom:.2rem;}
    .stTabs [data-baseweb="tab-list"] {gap:.3rem;}
    .stTabs [data-baseweb="tab"] {padding:.4rem .9rem; font-weight:600;}
    .cards {display:grid; grid-template-columns:1fr 1fr; gap:.6rem; margin:.3rem 0;}
    .card {background:#fff; border:1px solid #e3e7ee; border-radius:12px; padding:.6rem .85rem;}
    .card .label {color:#5b6576; font-size:.75rem; font-weight:600; text-transform:uppercase; letter-spacing:.04em;}
    .card .value {color:#1e3a5f; font-size:1.75rem; font-weight:700; line-height:1.15;}
    .card .unit {font-size:.9rem; color:#5b6576; font-weight:500;}
    .card .small {margin-top:.3rem; font-size:.75rem;}
    .card.muted .value {color:#8a94a6; font-size:1.1rem;}
    .badge {display:inline-block; padding:.1rem .5rem; border-radius:999px; font-size:.7rem; font-weight:600;}
    .b-measured {background:#e6f4f1; color:#0f5f58;}
    .b-interpolated {background:#e8f0fb; color:#1d4f91;}
    .b-estimated {background:#fdf1e7; color:#9a4a12;}
    .b-unavailable {background:#eef0f3; color:#5b6576;}
    .stats {display:grid; grid-template-columns:repeat(auto-fit, minmax(92px, 1fr)); gap:.45rem; margin:.3rem 0;}
    .stat {background:#f7f9fb; border:1px solid #e9edf2; border-radius:10px; padding:.4rem .6rem;}
    .s-label {color:#5b6576; font-size:.72rem; font-weight:600;}
    .s-value {color:#1e293b; font-size:1.05rem; font-weight:700;}
    .s-sub {color:#5b6576; font-size:.72rem; font-weight:500;}
    .small {color:#5b6576; font-size:.85rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


# --- cached resources --------------------------------------------------------
@st.cache_resource
def get_predictor() -> StrengthPredictor:
    return StrengthPredictor()


@st.cache_resource
def get_models():
    return evaluation.build_models()


@st.cache_data
def get_data():
    return data_loader.load_datasets()


predictor = get_predictor()
data = get_data()


# --- session state & callbacks ---------------------------------------------
QTY_KEYS = list(QUANTITY_LABELS)  # row order of the editable table
QTY_BASIS = {
    "water": "Fixed in all tests (Table 4.8)",
    "cement": "425 − CDA",
    "fine_aggregate": "Fixed in all tests (Table 4.8)",
    "coarse_aggregate": "Fixed in all tests (Table 4.8)",
    "cda_kg": "425 × CDA% / 100",
    "fibre_kg": "1530 × fibre% / 100",
}


def _init_state():
    ss = st.session_state
    ss.setdefault("cda_slider", DEFAULTS["cda"])
    ss.setdefault("cda_input", DEFAULTS["cda"])
    ss.setdefault("fibre_slider", DEFAULTS["fibre"])
    ss.setdefault("fibre_input", DEFAULTS["fibre"])
    ss.setdefault("keep_binder", True)
    ss.setdefault("estimate_7", True)
    ss.setdefault("result", None)
    ss.setdefault("editor_ver", 0)
    ss.setdefault("qty_notes", [])
    for key, value in calc.experimental_mix(DEFAULTS["cda"], DEFAULTS["fibre"]).items():
        ss.setdefault(f"q_{key}", float(value))


def _quantities() -> dict:
    return {k: float(st.session_state[f"q_{k}"]) for k in QTY_KEYS}


def derived_percentages(q: dict) -> tuple[float | None, float]:
    """CDA % of binder (mass) and fibre % by volume implied by the quantities."""
    binder = q["cement"] + q["cda_kg"]
    cda = q["cda_kg"] / binder * 100.0 if binder > 0 else None
    return cda, q["fibre_kg"] / calc.FIBRE_DENSITY_KG_M3 * 100.0


def _set_percentages_from_quantities():
    """Move the sliders to match edited quantities (when inside the slider ranges)."""
    ss = st.session_state
    cda, fibre = derived_percentages(_quantities())
    notes = []
    if cda is not None and CDA_MIN <= cda <= CDA_MAX:
        ss.cda_slider = ss.cda_input = round(cda, 2)
    elif cda is not None:
        notes.append(f"These quantities give {cda:.2f}% CDA, outside the tested 0–20% range.")
    if FIBRE_MIN <= fibre <= FIBRE_MAX:
        ss.fibre_slider = ss.fibre_input = round(fibre, 2)
    else:
        notes.append(f"These quantities give {fibre:.2f}% fibre, outside the tested 0–2% range.")
    ss.qty_notes = notes


def _apply_percentages():
    """Slider/number change: recompute cement, CDA and fibre; keep water and aggregates."""
    ss = st.session_state
    mix = calc.experimental_mix(ss.cda_input, ss.fibre_input)
    for key in ("cement", "cda_kg", "fibre_kg"):
        ss[f"q_{key}"] = round(float(mix[key]), 2)
    ss.qty_notes = []
    ss.editor_ver += 1


def _sync(src: str, dst: str):
    st.session_state[dst] = st.session_state[src]
    _apply_percentages()


def _on_quantity_edit():
    ss = st.session_state
    edits = ss.get(f"qty_editor_{ss.editor_ver}", {}).get("edited_rows", {})
    for row, change in edits.items():
        key = QTY_KEYS[int(row)]
        value = change.get("kg/m³")
        if value is None:
            continue  # cleared cell: keep previous value
        ss[f"q_{key}"] = float(value)
        if ss.keep_binder and key == "cda_kg":
            ss.q_cement = round(calc.BASE_CEMENT_KG - float(value), 2)
        elif ss.keep_binder and key == "cement":
            ss.q_cda_kg = round(calc.BASE_CEMENT_KG - float(value), 2)
    _set_percentages_from_quantities()
    ss.editor_ver += 1


def _load_computed_quantities():
    ss = st.session_state
    for key, value in calc.experimental_mix(ss.cda_input, ss.fibre_input).items():
        ss[f"q_{key}"] = round(float(value), 2)
    ss.qty_notes = []
    ss.editor_ver += 1


def _reset():
    ss = st.session_state
    ss.cda_slider = ss.cda_input = DEFAULTS["cda"]
    ss.fibre_slider = ss.fibre_input = DEFAULTS["fibre"]
    ss.keep_binder = True
    ss.estimate_7 = True
    ss.result = None
    _load_computed_quantities()


def _switch_to_10_cda():
    st.session_state.cda_slider = st.session_state.cda_input = SUPPORTED_FIBRE_CDA
    _apply_percentages()
    _run_prediction()


def _run_prediction():
    ss = st.session_state
    quantities = _quantities()
    result = {"quantities": dict(quantities), "estimate_7": ss.estimate_7, "cda": None, "fibre": None,
              "errors": [], "deviations": [], "prediction": None, "indicators": None}
    check = validate_inputs(0, 0, quantities)  # quantity checks
    cda, fibre = derived_percentages(quantities)
    if check.ok:
        check.extend(validate_inputs(cda, fibre))  # derived-percentage range checks
    result["cda"], result["fibre"] = cda, fibre
    if not check.ok:
        result["errors"] = check.errors
        ss.result = result
        return
    result["indicators"] = calc.mix_indicators(quantities)
    result["deviations"] = compare_with_experimental_mix(cda, fibre, quantities)
    if not result["deviations"]:
        result["prediction"] = predictor.predict(cda, fibre, estimate_7_day=ss.estimate_7)
    ss.result = result


_init_state()

# --- Header (compact) ----------------------------------------------------------
st.markdown(
    """
    <div class="hero">
      <h1>Concrete Strength Predictor</h1>
      <span class="tag">M30 Concrete · Cow Dung Ash · Palmyra Fibre</span>
    </div>
    <div class="sub">Predict the compressive strength of sustainable concrete using experimental mix
    proportions and research-based data.</div>
    """,
    unsafe_allow_html=True,
)
st.markdown(f"<div class='disclaimer'>⚠️ {DISCLAIMER}</div>", unsafe_allow_html=True)


def _card(label: str, value: float | None, kind: str, note: str = "") -> str:
    badge = {MEASURED: "Experimental", INTERPOLATED: "Interpolated", ESTIMATED: "Estimated",
             UNAVAILABLE: "Unavailable"}[kind]
    if value is None:
        body, cls = '<div class="value">Data unavailable</div>', "card muted"
    else:
        body, cls = f'<div class="value">{value:.2f} <span class="unit">MPa</span></div>', "card"
    return (f'<div class="{cls}"><div class="label">{label}</div>{body}'
            f'<span class="badge b-{kind}">{badge}</span>'
            f'{f"<div class=small>{note}</div>" if note else ""}</div>')


def _stats(items: list[tuple[str, str]]) -> str:
    cells = "".join(f'<div class="stat"><div class="s-label">{k}</div><div class="s-value">{v}</div></div>'
                    for k, v in items)
    return f'<div class="stats">{cells}</div>'


tab_predict, tab_charts, tab_data, tab_method, tab_model = st.tabs(
    ["🧮 Predict", "📈 Charts", "📋 Dataset", "📐 Formulas & Method", "🤖 Model Comparison"]
)

# =============================== TAB 1: PREDICT ===============================
with tab_predict:
    left, right = st.columns([1, 1], gap="medium")

    with left:
        with st.container(border=True):
            st.markdown("#### 1 · Choose the mix")
            c1, c2 = st.columns([3, 1])
            c1.slider("CDA replacement (% of cement, by mass)", CDA_MIN, CDA_MAX, step=0.5, key="cda_slider",
                      on_change=_sync, args=("cda_slider", "cda_input"))
            c2.number_input("CDA %", CDA_MIN, CDA_MAX, step=0.1, key="cda_input", format="%.2f",
                            on_change=_sync, args=("cda_input", "cda_slider"))
            f1, f2 = st.columns([3, 1])
            f1.slider("Palmyra fibre (% by volume, added)", FIBRE_MIN, FIBRE_MAX, step=0.05, key="fibre_slider",
                      on_change=_sync, args=("fibre_slider", "fibre_input"))
            f2.number_input("Fibre %", FIBRE_MIN, FIBRE_MAX, step=0.05, key="fibre_input", format="%.2f",
                            on_change=_sync, args=("fibre_input", "fibre_slider"))
            if st.session_state.fibre_input > 0 and abs(st.session_state.cda_input - SUPPORTED_FIBRE_CDA) > 1e-9:
                st.warning(f"Fibre was only tested with {SUPPORTED_FIBRE_CDA:g}% CDA, so this mix cannot be "
                           "predicted.", icon="⚠️")

        with st.container(border=True):
            st.markdown("#### 2 · Material quantities (kg/m³) — click a value to edit")
            st.checkbox("Keep binder (cement + CDA) at 425 kg/m³", key="keep_binder",
                        help="When ticked, editing CDA adjusts cement and vice versa.")
            q_now = _quantities()
            cda_d, fibre_d = derived_percentages(q_now)
            tested = calc.experimental_mix(cda_d if cda_d is not None else 0.0, fibre_d)
            qty = pd.DataFrame({
                "Material": [QUANTITY_LABELS[k] for k in QTY_KEYS],
                "kg/m³": [round(q_now[k], 2) for k in QTY_KEYS],
                "Tested mix": [round(tested[k], 2) for k in QTY_KEYS],
                "Basis": [QTY_BASIS[k] for k in QTY_KEYS],
            })
            st.data_editor(
                qty, key=f"qty_editor_{st.session_state.editor_ver}", hide_index=True, width="stretch",
                on_change=_on_quantity_edit, disabled=["Material", "Tested mix", "Basis"],
                column_config={
                    "kg/m³": st.column_config.NumberColumn("kg/m³ ✎", min_value=0.0, step=0.01, format="%.2f",
                                                           help="Click a value to edit it"),
                    "Tested mix": st.column_config.NumberColumn(
                        "Tested mix", format="%.2f",
                        help="What the report's mix design uses for the CDA% and fibre% these quantities imply"),
                },
            )
            if cda_d is not None and q_now["water"] > 0:
                wb = calc.water_binder_ratio(q_now["water"], q_now["cement"], q_now["cda_kg"])
                st.caption(f"Implied: **{cda_d:.2f}% CDA**, **{fibre_d:.2f}% fibre**, w/b **{wb:.3f}**")
            for note in st.session_state.qty_notes:
                st.warning(note, icon="⚠️")
            changed = [QUANTITY_LABELS[k] for k in QTY_KEYS if abs(q_now[k] - tested[k]) > 0.05]
            if changed:
                st.info("Differs from the tested mix: " + ", ".join(changed) + ". Strength is predicted only "
                        "for mixes the report tested; ratios and cement savings are still shown.", icon="ℹ️")
            st.checkbox("Show estimated 7-day strength for fibre mixes (not experimentally validated)",
                        key="estimate_7")
            b1, b2, b3 = st.columns([2, 1, 2])
            b1.button("Predict Strength", type="primary", on_click=_run_prediction, width="stretch",
                      key="predict_btn")
            b2.button("Reset", on_click=_reset, width="stretch")
            b3.button("Restore tested quantities", on_click=_load_computed_quantities, width="stretch")

    result = st.session_state.result
    pred = result["prediction"] if result else None

    with right:
        with st.container(border=True):
            st.markdown("#### 3 · Predicted compressive strength")
            if result is None:
                st.markdown("<div class='small'>Choose a mix on the left and click <b>Predict Strength</b>.<br>"
                            "Values marked <b>Experimental</b> are measured results from the report; "
                            "<b>Interpolated</b> values lie between two measured mixes; <b>Estimated</b> values "
                            "use an assumption and are not validated.</div>", unsafe_allow_html=True)
            else:
                if (_quantities(), st.session_state.estimate_7) != (result["quantities"], result["estimate_7"]):
                    st.caption("Inputs changed since the last prediction. Click **Predict Strength** to update.")
                if result["cda"] is not None:
                    st.markdown(f"<div class='small'>Mix: <b>{result['cda']:.2f}% CDA</b>, "
                                f"<b>{result['fibre']:.2f}% Palmyra fibre</b></div>", unsafe_allow_html=True)
                for err in result["errors"]:
                    st.error(err)
                if result["deviations"]:
                    st.warning("**Custom composition is outside the experimental design.** The available dataset "
                               "does not support a reliable strength prediction for this mix, so none is shown.",
                               icon="⚠️")
                    st.markdown("\n".join(f"- {d}" for d in result["deviations"]))
                if pred is not None and not pred.ok:
                    for m in pred.messages:
                        (st.error if pred.status == "invalid" else st.warning)(m)
                    if pred.status == "unsupported":
                        st.button(f"Switch to {SUPPORTED_FIBRE_CDA:g}% CDA", on_click=_switch_to_10_cda)

                if pred is not None and pred.ok:
                    note7 = "Not experimentally validated" if pred.kind_7 == ESTIMATED else ""
                    st.markdown(
                        f"<div class='cards'>{_card('7-day strength', pred.strength_7, pred.kind_7, note7)}"
                        f"{_card('28-day strength', pred.strength_28, pred.kind_28)}</div>",
                        unsafe_allow_html=True)

                ind = result["indicators"]
                if ind is not None:
                    dev = (calc.strength_development_percent(pred.strength_7, pred.strength_28)
                           if pred and pred.ok else None)
                    st.markdown(_stats([
                        ("7 → 28-day gain", f"{dev:.1f} %" if dev is not None else "—"),
                        ("Water / binder", f"{ind['water_binder_ratio']:.3f}"),
                        ("Water / cement", f"{ind['water_cement_ratio']:.3f}"),
                        ("Cement saved", f"{ind['cement_reduction_percent']:.1f} %<div class='s-sub'>"
                                         f"{ind['cement_reduction_kg']:.2f} kg/m³</div>"),
                    ]), unsafe_allow_html=True)

                if pred is not None and pred.ok:
                    st.markdown(f"<div class='small'><b>Method:</b> {pred.method}<br>"
                                f"<b>Source:</b> {', '.join(pred.sources)}</div>", unsafe_allow_html=True)
                    for n in pred.notes:
                        st.caption(n)

        if pred is not None and pred.ok:
            with st.container(border=True):
                st.markdown("#### 4 · Comparison with M30 (30 MPa)")
                diff = pred.strength_28 - calc.M30_CHARACTERISTIC_MPA
                verdict = ("Equal to 30 MPa" if abs(diff) < 0.005
                           else "Above 30 MPa" if diff > 0 else "Below 30 MPa")
                color = "#0f766e" if diff >= 0 else "#b42318"
                st.markdown(_stats([
                    ("Predicted 28-day", f"{pred.strength_28:.2f} MPa"),
                    ("M30 reference", "30.00 MPa"),
                    ("Result", f"<span style='color:{color}'>{verdict} ({diff:+.2f})</span>"),
                ]), unsafe_allow_html=True)
                st.caption("Numerical comparison only. It does not mean the concrete is safe, approved or "
                           "compliant; acceptance needs laboratory testing to the applicable standards "
                           "(e.g. IS 456, IS 516).")
                q = result["quantities"]
                row = {
                    "cda_percent": result["cda"], "fibre_percent": result["fibre"],
                    **{f"{k}_kg_m3": round(v, 2) for k, v in q.items()},
                    "strength_7_days_mpa": None if pred.strength_7 is None else round(pred.strength_7, 2),
                    "strength_7_days_type": pred.kind_7,
                    "strength_28_days_mpa": round(pred.strength_28, 2),
                    "strength_28_days_type": pred.kind_28,
                    "water_binder_ratio": round(result["indicators"]["water_binder_ratio"], 4),
                    "cement_reduction_percent": round(result["indicators"]["cement_reduction_percent"], 2),
                    "method": pred.method, "sources": "; ".join(pred.sources),
                }
                st.download_button("Download prediction (CSV)", pd.DataFrame([row]).to_csv(index=False),
                                   file_name="strength_prediction.csv", mime="text/csv")

sel = pred if (pred is not None and pred.ok) else None

# =============================== TAB 2: CHARTS ================================
with tab_charts:
    st.caption("Diamonds mark your predicted mix · hatched bars are estimates · solid lines join results from the "
               "same experiment · the grey dotted segment links two different experiments · the grey square "
               "(33.41 MPa) is the Table 7.5 control at 0% CDA.")
    g1, g2 = st.columns(2)
    with g1:
        st.plotly_chart(charts.cda_effect_chart(data["cda_strength"], sel), width="stretch")
    with g2:
        st.plotly_chart(charts.fibre_effect_chart(data["fibre_strength"], predictor.ref_28, sel), width="stretch")
    g3, g4 = st.columns(2)
    with g3:
        if sel is not None:
            st.plotly_chart(charts.age_comparison_bar(sel), width="stretch")
        else:
            st.info("The 7-day vs 28-day bar chart appears after a supported prediction on the Predict tab.")
    with g4:
        qty_for_chart = result["quantities"] if result and not result["errors"] else _quantities()
        st.plotly_chart(charts.composition_donut(qty_for_chart), width="stretch")

# =============================== TAB 3: DATASET ===============================
STRENGTH_COLS = {"specimen": "Specimen", "cda_percent": "CDA %", "fibre_percent": "Fibre %",
                 "strength_7_days": "7-day (MPa)", "strength_28_days": "28-day (MPa)"}
MIX_COLS = {"mix_id": "Mix", "cda_percent": "CDA %", "fibre_percent": "Fibre %", "water": "Water",
            "cement": "Cement", "fine_aggregate": "FA", "coarse_aggregate": "CA", "cda_kg": "CDA",
            "fibre_kg": "Fibre"}

with tab_data:
    st.caption("All values are copied from the research report. Nothing is generated or filled in.")
    d1, d2 = st.columns(2)
    with d1:
        st.markdown(f"**Compressive strength — CDA only**  \n<span class='small'>{data_loader.SOURCES['cda_strength']}</span>",
                    unsafe_allow_html=True)
        st.dataframe(data["cda_strength"].rename(columns=STRENGTH_COLS), hide_index=True, width="stretch")
        st.markdown(f"**Mix proportions — CDA**  \n<span class='small'>{data_loader.SOURCES['cda_mix']}</span>",
                    unsafe_allow_html=True)
        st.dataframe(data["cda_mix"].rename(columns=MIX_COLS), hide_index=True, width="stretch")
    with d2:
        st.markdown(f"**Compressive strength — 10% CDA + fibre**  \n<span class='small'>{data_loader.SOURCES['fibre_strength']}</span>",
                    unsafe_allow_html=True)
        st.dataframe(data["fibre_strength"].astype({"strength_7_days": "object"}).fillna("not tested")
                     .rename(columns=STRENGTH_COLS), hide_index=True, width="stretch")
        st.markdown(f"**Mix proportions — CDA + fibre**  \n<span class='small'>{data_loader.SOURCES['fibre_mix']}</span>",
                    unsafe_allow_html=True)
        st.dataframe(data["fibre_mix"].rename(columns=MIX_COLS), hide_index=True, width="stretch")
    st.caption("Mix quantities in kg/m³ · FA = fine aggregate · CA = coarse aggregate")
    st.markdown(
        """
**Notes on the data**
- **Missing values:** Table 7.5 has 28-day strength only; 7-day fibre values are stored empty (not zero).
- **Two controls:** 32.67 MPa (Table 7.2) and 33.41 MPa (Table 7.5) for 0% CDA, 0% fibre are kept separately.
  33.41 MPa is **not** mix M1, which has 10% CDA.
- **Replacement vs addition:** CDA *replaces* cement by mass (cement + CDA = 425 kg/m³); fibre is *added* by volume.
- **Figure vs table:** Figure 7.11 shows 23.53 MPa for 2% fibre; Table 7.5 lists 23.26 MPa. The table value is used.
- Split tensile and flexural results are stored in `data/other_strength_tests.csv` and never used as compressive strength.
"""
    )
    dl1, dl2, _ = st.columns([1, 1, 2])
    dl1.download_button("Download strength data (CSV)", data_loader.combined_strength_table().to_csv(index=False),
                        file_name="compressive_strength_dataset.csv", mime="text/csv", width="stretch")
    dl2.download_button("Download mix proportions (CSV)",
                        pd.concat([data["cda_mix"], data["fibre_mix"]], ignore_index=True).to_csv(index=False),
                        file_name="mix_proportions.csv", mime="text/csv", width="stretch")

# ========================== TAB 4: FORMULAS & METHOD ==========================
with tab_method:
    m1, m2 = st.columns(2)
    with m1:
        st.markdown("##### Mix quantities")
        st.markdown("**1. CDA quantity** (replaces cement by mass)")
        st.latex(r"CDA_{kg} = 425 \times \frac{CDA\%}{100}")
        st.markdown("**2. Remaining cement**")
        st.latex(r"Cement_{kg} = 425 - CDA_{kg}")
        st.markdown("**3. Palmyra fibre** (added by volume, density 1530 kg/m³)")
        st.latex(r"Fibre_{kg} = 1530 \times \frac{Fibre\%}{100}")
        st.markdown("**4. Water ratios**")
        st.latex(r"\frac{w}{b} = \frac{Water}{Cement + CDA} \qquad \frac{w}{c} = \frac{Water}{Cement}")
    with m2:
        st.markdown("##### Strength")
        st.markdown("**5. Compressive strength** (Section 6.1.1, 150 mm cube, A = 22 500 mm²)")
        st.latex(r"f_c = \frac{P \times 1000}{A}\ \text{N/mm}^2 \quad (P\ \text{in kN})")
        st.markdown("**6. Average strength**")
        st.latex(r"f_{avg} = \frac{1}{n}\sum_{i=1}^{n} f_i")
        st.markdown("**7. Strength development · 8. Cement reduction**")
        st.latex(r"\Delta = \frac{f_{28} - f_7}{f_7}\times 100 \qquad Reduction\% = \frac{425 - Cement}{425}\times 100")
        st.caption("Formula 5 converts a measured failure load into strength; it cannot predict strength from mix "
                   "proportions. Predictions use the measured results.")
    st.markdown(
        """
##### How the prediction works
1. **Fibre = 0** → Table 7.2 (0–20% CDA). A tested percentage returns the recorded value; anything in between lies on
   the straight line joining the two nearest results. *Example:* 7.5% CDA → (29.33 + 30.12) / 2 = **29.73 MPa**.
2. **Fibre > 0** → Table 7.5, only at **10% CDA** (the only CDA level tested with fibre). Between 0 and 0.5% fibre the
   zero-fibre point is 30.12 MPa from Table 7.2 — a different experiment, and the app says so.
3. **No extrapolation** outside 0–20% CDA or 0–2% fibre, and no prediction for untested combinations.
4. **Optional 7-day estimate for fibre mixes:** 28-day × 18.12 / 30.12 (= 0.6016, the 10% CDA ratio). This is an
   assumption, not from the report, and is always labelled *"Not Experimentally Validated"*.
"""
    )

# ========================== TAB 5: MODEL COMPARISON ===========================
with tab_model:
    st.caption("Optional academic comparison. Interpolation stays the default prediction method.")
    models = get_models()
    rows = []
    for key in ("7", "28"):
        m = models[key]
        names = {"cda_percent": "CDA%", "fibre_percent": "Fibre%"}
        terms = " ".join(f"{'−' if v < 0 else '+'} {abs(v):.3f}·{names[k]}" for k, v in m.coefficients.items())
        rows.append({"Model": m.name, "Features": ", ".join(names[f] for f in m.features), "Samples": m.n_samples,
                     "LOOCV MAE (MPa)": round(m.mae, 2), "LOOCV RMSE (MPa)": round(m.rmse, 2),
                     "Equation (MPa)": f"f = {m.intercept:.2f} {terms}"})
    cda_df = data["cda_strength"]
    for col, label in (("strength_7_days", "7-day"), ("strength_28_days", "28-day")):
        r = evaluation.interpolation_loocv(cda_df["cda_percent"], cda_df[col])
        rows.append({"Model": f"Interpolation ({label}, Table 7.2 interior points)", "Features": "CDA%",
                     "Samples": r["n"], "LOOCV MAE (MPa)": round(r["mae"], 2),
                     "LOOCV RMSE (MPa)": round(r["rmse"], 2), "Equation (MPa)": "piecewise linear"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if sel is not None:
        rp = evaluation.regression_predict(models, sel.cda_percent, sel.fibre_percent)
        st.markdown(f"**At your mix:** regression 28-day **{rp['28']:.2f} MPa**"
                    + (f", 7-day **{rp['7']:.2f} MPa**" if sel.fibre_percent == 0 else "")
                    + f" · interpolation 28-day **{sel.strength_28:.2f} MPa**")
    st.caption("Small-sample limitation: 5 points (7-day) and 10 points (28-day). These errors describe how well a "
               "straight line fits this dataset; they are not a general accuracy figure. The 7-day model uses CDA "
               "only, because fibre was always 0 where 7-day strength was measured.")
    st.markdown("**Leave-one-out predictions (28-day regression)**")
    st.dataframe(models["28"].loo_table.rename(columns={
        "source": "Source", "cda_percent": "CDA %", "fibre_percent": "Fibre %",
        "strength_28_days": "Measured 28-day (MPa)", "loo_prediction": "Predicted when left out (MPa)",
        "error": "Error (MPa)"}), hide_index=True, width="stretch")

