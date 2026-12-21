# Concrete Strength Predictor

**M30 Concrete Strength Prediction Using Cow Dung Ash and Palmyra Fibre**

A single-page Streamlit dashboard that predicts the 7-day and 28-day compressive strength (N/mm², MPa) of M30 concrete in which cement is partly replaced by Cow Dung Ash (CDA) and Palmyra fibre is added. Every prediction comes from the experimental results in the research report:

> *Experimental Investigation on Strength and Flexural Behaviour of Concrete Incorporating Cow Dung Ash and Palmyra Fibre with Scanning Electron Microscope Analysis*, Department of Civil Engineering, Kongu Engineering College, 2026.

> **Disclaimer.** This application provides research-based strength estimates using limited experimental data. Predictions are intended for academic purposes and must not replace laboratory testing or professional structural engineering assessment.

---

## Problem statement

Cement production uses natural resources and releases a lot of CO₂. CDA, an agricultural waste, can replace part of the cement, and Palmyra fibre, a natural fibre, can be added to control cracking. Both change the strength of the concrete. The report tested a fixed set of mixes. This tool lets a user pick a mix within the tested range and see the measured or interpolated compressive strength, with a clear statement of where each number came from.

## Objective

Take mix proportions as input and return:

- average compressive strength at 7 days
- average compressive strength at 28 days

The tool should stay simple, transparent and easy to explain in a viva.

## Technology

Python, Streamlit, Pandas, NumPy, Scikit-learn, Plotly and Pytest. It runs locally with one command, with no backend server, database or external API.

## Project structure

```text
concrete-strength-predictor/
├── app.py                    # Streamlit dashboard (single page)
├── requirements.txt
├── data/                     # CSVs extracted from the report
│   ├── cda_mix.csv           # Table 4.9
│   ├── fibre_mix.csv         # Table 4.10
│   ├── cda_strength.csv      # Table 7.2
│   ├── fibre_strength.csv    # Table 7.5
│   └── other_strength_tests.csv  # Tables 7.3/7.4/7.6/7.7 (not used for prediction)
├── src/
│   ├── calculations.py       # Formulas 1–8
│   ├── predictor.py          # Interpolation engine
│   ├── data_loader.py        # CSV loading + source labels
│   ├── validation.py         # Input checks
│   ├── charts.py             # Plotly figures
│   └── evaluation.py         # Optional linear regression + LOOCV
├── tests/                    # pytest suite (47 tests)
├── documents/DATA_SOURCES.md # Table/page of every value, inconsistencies found
└── .streamlit/config.toml    # Light theme
```

## Dataset

| Dataset | Source | Content |
|---|---|---|
| CDA mix | Table 4.9 (p.23) | 0, 5, 10, 15, 20 % CDA |
| CDA + fibre mix | Table 4.10 (p.24) | 10 % CDA, fibre 0, 0.5, 1, 1.5, 2 % |
| CDA strength | Table 7.2 (p.34) | 7-day and 28-day |
| CDA + fibre strength | Table 7.5 (p.41) | 28-day only; 7-day left empty (null) |

Points to know (details in [documents/DATA_SOURCES.md](documents/DATA_SOURCES.md)):

- The two controls (0 % CDA, 0 % fibre) differ: **32.67 MPa** in Table 7.2 and **33.41 MPa** in Table 7.5. Both are kept as separate series, and 33.41 is *not* treated as mix M1 (which has 10 % CDA).
- CDA replaces cement **by mass**. Fibre is **added by volume**.
- Split tensile and flexural results are stored, but they are never used as compressive strength.

## Inputs and outputs

| Input | Unit | Default | Range |
|---|---|---:|---|
| CDA replacement | % | 10 | 0–20 |
| Palmyra fibre | % vol | 0 | 0–2 |
| Water | kg/m³ | 191 | editable (fixed in all tests) |
| Cement | kg/m³ | 382.5 | 425 − CDA |
| Fine aggregate | kg/m³ | 659 | editable (fixed in all tests) |
| Coarse aggregate | kg/m³ | 1131 | editable (fixed in all tests) |
| CDA | kg/m³ | 42.5 | 425 × CDA% / 100 |
| Fibre | kg/m³ | 0 | 1530 × fibre% / 100 |

Outputs: 7-day and 28-day strength (each tagged *Experimental*, *Interpolated*, *Estimated* or *Unavailable*), 7→28-day strength gain, water/binder and water/cement ratios, cement reduction (% and kg/m³), the method and source table, and a comparison with the 30 MPa M30 reference.

**Editable quantities.** Every value in the *Material quantities* table can be edited.
- Moving a slider recomputes cement, CDA and fibre. Water and aggregates keep whatever you typed.
- Editing CDA or fibre kg moves the sliders to the implied percentage: CDA % = CDA / (cement + CDA) × 100, fibre % = fibre / 1530 × 100.
- With **Keep binder at 425 kg/m³** ticked (the default), editing CDA adjusts cement and vice versa, so the mix stays inside the tested design.
- The *Tested mix* column shows what the report used for the implied percentages. If any value differs (for example changed water, aggregates, or a binder other than 425 kg/m³), the app lists the differences and still shows ratios and cement savings, but gives **no** strength prediction, because the experiments never varied those quantities.

## Formulas

| # | Formula |
|---|---|
| 1 | CDA (kg) = 425 × CDA% / 100 |
| 2 | Cement (kg) = 425 − CDA |
| 3 | Fibre (kg) = 1530 × Fibre% / 100 |
| 4 | w/b = Water / (Cement + CDA)  ·  w/c = Water / Cement |
| 5 | f = P × 1000 / A, A = 150 × 150 = 22 500 mm² (Section 6.1.1) |
| 6 | f_avg = Σ fᵢ / n |
| 7 | Gain % = (f₂₈ − f₇) / f₇ × 100 (only if both values exist and f₇ > 0) |
| 8 | Cement reduction = 425 − Cement; % = reduction / 425 × 100 |

Formula 5 converts a measured failure load into strength. It cannot predict strength from mix proportions, so predictions use the measured results.

## Prediction method

**Piecewise linear interpolation** (default):

- **Fibre = 0** uses Table 7.2. A tested CDA % returns the recorded value. A value in between lies on the straight line joining the two nearest results. Example: 7.5 % → 28-day (29.33 + 30.12)/2 = 29.73 MPa.
- **Fibre > 0** uses Table 7.5, valid **only at 10 % CDA** (the only CDA level tested with fibre). Between 0 and 0.5 % fibre, the zero-fibre end point is the 10 % CDA result of 30.12 MPa from **Table 7.2**, a different series. The app discloses this.
- **Optional 7-day estimate for fibre mixes:** 28-day × 18.12/30.12 (0.6016, the ratio for the 10 % CDA mix). This is a *modelling assumption, not from the report*. It is labelled "Estimated 7-Day Strength — Not Experimentally Validated" and can be switched off.
- No extrapolation beyond 0–20 % CDA or 0–2 % fibre. No prediction for fibre with CDA ≠ 10 %.

## Machine-learning comparison (optional)

Two `LinearRegression` models, scored with leave-one-out cross-validation:

| Model | Features | Samples | LOOCV MAE | LOOCV RMSE |
|---|---|---:|---:|---:|
| 7-day | CDA % (fibre is always 0 where 7-day data exists) | 5 | 1.69 MPa | 1.93 MPa |
| 28-day | CDA %, fibre % | 10 | 1.36 MPa | 1.56 MPa | With 5–10 points these numbers only describe how well a straight line fits this small dataset. They are not an accuracy claim. Derived 7-day estimates are never used as training labels. Interpolation remains the default.

## Installation and running

```bash
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # macOS / Linux
pip install -r requirements.txt
streamlit run app.py
```

Run the tests:

```bash
python -m pytest -v
```

## Test cases (all automated in `tests/`)

| # | Input | Expected | Result |
|---|---|---|---|
| 1 | 0 % CDA, 0 % fibre | 19.81 / 32.67 MPa (measured) | ✅ |
| 2 | 10 % CDA, 0 % fibre | cement 382.5, CDA 42.5; 18.12 / 30.12 MPa | ✅ |
| 3 | 10 % CDA, 1 % fibre | fibre 15.30 kg; 28-day 28.67 (measured); 7-day ≈ 17.25 (estimate, labelled) | ✅ |
| 4 | 7.5 % CDA, 0 % fibre | ≈ 18.18 / 29.73 MPa (interpolated) | ✅ |
| 5 | 15 % CDA, 1 % fibre | unsupported warning, no strength | ✅ |
| 6 | 25 % CDA, −1 % fibre | validation error, no prediction | ✅ |

## Limitations

- Only 10 compressive-strength averages exist (5 + 5), with no replicate-level data or failure loads.
- Fibre effects are known only at 10 % CDA, and only at 28 days.
- Water, aggregates and total binder were never varied, so the tool cannot predict outside the tested design.
- The two control results differ by 0.74 MPa, which gives a rough sense of batch-to-batch variation.
- Straight-line interpolation assumes linear behaviour between tested points.
- The M30 comparison is numerical only. Acceptance of concrete requires laboratory testing to IS 456 / IS 516.

## Future enhancements

- Test fibre at other CDA levels (5 %, 15 %) and at 7 days to remove the cross-series anchor and the ratio estimate.
- Record individual cube failure loads so that Formulas 5 and 6 can be applied in the app.
- Add split tensile and flexural prediction (data already stored).
- Add replicate results so that uncertainty bands can be shown.

## Viva explanation (in simple words)

1. **What does it do?** You choose how much cement is replaced by cow dung ash and how much palmyra fibre is added. The app shows the compressive strength we measured for that mix, or a value between two measured mixes.
2. **Where do the numbers come from?** Directly from Table 7.2 (CDA mixes) and Table 7.5 (CDA + fibre mixes) of our report. Nothing is invented.
3. **How does it predict in between?** Straight-line interpolation. For 7.5 % CDA it takes the midpoint of the 5 % and 10 % results.
4. **Why not a big ML model?** We have only 10 strength results. A complex model would just memorise them. Interpolation is honest and easy to check by hand. A linear regression is shown only for comparison.
5. **Why is 7-day fibre strength "estimated"?** We tested fibre cubes only at 28 days. The optional 7-day value scales the 28-day result by the 7/28-day ratio of the 10 % CDA mix (0.60). It is an assumption and is labelled so.
6. **Why no prediction for 15 % CDA + fibre?** We never cast that mix, so any number would be a guess.
7. **What are the main findings?** More CDA lowers compressive strength (32.67 → 25.39 MPa at 28 days). More fibre at 10 % CDA also lowers compressive strength (30.24 → 23.26 MPa). Fibre does improve split tensile and flexural strength (Tables 7.6 and 7.7).


# 👨‍💻 Author

**Sanjay N**

🚀 Freelancer

🐙 Email: sanjayn29.aiml@gmail.com

🌐 Portfolio: https://sanjayn.me

💼 LinkedIn: https://linkedin.com/in/sanjayn29

---

## ⭐ Support

If you find this repository useful, please give it a ⭐ on GitHub.
