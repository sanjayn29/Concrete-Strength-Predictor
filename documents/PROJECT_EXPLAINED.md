# Concrete Strength Predictor: Explained Simply

## 1. What is this project?

This project is a small web app. You tell it how you want to make your concrete, and it tells you how strong that concrete will be.

It answers one question:

> "If I replace some cement with **cow dung ash** and add some **palmyra fibre**, how strong will my **M30 concrete** be after **7 days** and **28 days**?"

Every answer comes from real laboratory tests. These were done for the research report *"Experimental Investigation on Strength and Flexural Behaviour of Concrete Incorporating Cow Dung Ash and Palmyra Fibre"* (Kongu Engineering College, 2026).

---

## 2. Why does this project exist?

- **Cement is bad for the environment.** Making cement uses a lot of energy and releases a lot of CO₂.
- **Cow Dung Ash (CDA)** is farm waste. It is burnt cow dung, and it is rich in silica (69.8 %). It can replace a part of the cement.
- **Palmyra fibre** is a natural plant fibre. Adding it to concrete helps to control cracks.
- **The catch:** both of them change how strong the concrete is. An engineer needs to know by how much.

The lab tested only a few fixed mixes. This app turns those results into a simple tool: pick a mix and see its strength, along with where that number came from.

---

## 3. Key words in simple English

| Word | Meaning |
|---|---|
| **M30 concrete** | A grade of concrete designed to reach **30 MPa** strength after 28 days. |
| **Compressive strength** | How much squeezing force the concrete can take before it breaks. It is measured in MPa (N/mm²). |
| **7-day / 28-day strength** | Strength measured 7 days and 28 days after casting. Concrete gets stronger with time, and 28 days is the standard check. |
| **CDA %** | How much of the cement is replaced by cow dung ash, by weight. 10 % CDA means 10 % less cement. |
| **Fibre %** | How much palmyra fibre is added, by volume. It is added on top of the mix and does not replace anything. |
| **Binder** | Cement + CDA together. In every tested mix this stays at **425 kg/m³**. |
| **w/b ratio** | Water ÷ binder. This mix uses 191 ÷ 425 = **0.45**. |
| **Interpolation** | Estimating a value **between** two known values by drawing a straight line between them. |

---

## 4. The data behind the app

The app uses only **10 measured strength results**, taken from two tables in the report.

**Table 7.2: Cow dung ash only (no fibre)**

| CDA % | 7-day (MPa) | 28-day (MPa) |
|---:|---:|---:|
| 0 | 19.81 | 32.67 |
| 5 | 18.23 | 29.33 |
| 10 | 18.12 | 30.12 |
| 15 | 16.67 | 27.46 |
| 20 | 12.42 | 25.39 |

**Table 7.5: 10 % CDA + palmyra fibre (28-day only)**

| Fibre % | 28-day (MPa) |
|---:|---:|
| 0 (control, 0 % CDA) | 33.41 |
| 0.5 | 30.24 |
| 1.0 | 28.67 |
| 1.5 | 24.87 |
| 2.0 | 23.26 |

**What the data shows:**
- More CDA leads to **lower** compressive strength.
- More fibre also leads to **lower** compressive strength, but fibre **improves** tensile and bending (flexural) strength. That data is stored in the project but is not used for prediction.

---

## 5. How the app works: the workflow

```mermaid
flowchart TD
    A[User opens the app] --> B[Choose CDA % and Fibre %<br/>or edit material quantities]
    B --> C[App calculates material quantities<br/>cement, CDA, fibre in kg/m³]
    C --> D{Are the inputs valid?<br/>CDA 0–20 %, Fibre 0–2 %, no negatives}
    D -- No --> E[Show error message<br/>no prediction]
    D -- Yes --> F{Does the mix match the<br/>tested lab design?}
    F -- No --> G[Show the differences, ratios and cement saving<br/>but no strength prediction]
    F -- Yes --> H{Is Fibre = 0?}
    H -- Yes --> I[Use Table 7.2<br/>exact value or interpolate between CDA results]
    H -- No --> J{Is CDA = 10 %?}
    J -- No --> K[Unsupported mix warning<br/>this was never tested]
    J -- Yes --> L[Use Table 7.5<br/>exact value or interpolate between fibre results]
    L --> M[Optional: estimate 7-day strength<br/>using the 7/28-day ratio, clearly labelled]
    I --> N[Show results]
    M --> N
    N --> O[7-day and 28-day strength, each tagged:<br/>Experimental / Interpolated / Estimated / Unavailable<br/>+ strength gain, ratios, cement saved, M30 check, charts]
```

### The same workflow in steps

1. **Input.** The user moves two sliders: **CDA %** (0–20) and **Fibre %** (0–2). They can also type the material quantities directly.
2. **Calculate quantities.** The app works out how much of each material is needed per m³:
   - CDA (kg) = 425 × CDA % ÷ 100
   - Cement (kg) = 425 − CDA
   - Fibre (kg) = 1530 × Fibre % ÷ 100
   - Water 191, fine aggregate 659, coarse aggregate 1131 (fixed in the lab tests)
3. **Validate.** The app checks that the numbers make sense: no negative values, no text, and the values must be inside the tested range. If something is wrong, it shows an error and stops.
4. **Compare with the lab design.** If the user changed something the lab never changed, like water or aggregates, the app explains the difference. It does **not** guess a strength for that mix.
5. **Predict.**
   - **No fibre:** look up Table 7.2. If the CDA % was tested, show that exact value. If not, take the straight-line value between the two nearest tested points.
   - **With fibre:** this works only at **10 % CDA**, because that is the only level tested with fibre. Look up Table 7.5 in the same way.
   - **Fibre with any other CDA %:** show a warning. That mix was never tested, so there is no honest answer.
6. **Show results.** The app shows the 7-day and 28-day strengths, each with a label saying where it came from. It also shows the strength gain from day 7 to day 28, the water ratios, how much cement was saved, and whether the mix reaches the 30 MPa M30 target. Charts show the result on the curve of tested mixes.

### A worked example

**Input:** 7.5 % CDA, 0 % fibre

- CDA = 425 × 7.5 / 100 = **31.875 kg**, cement = 425 − 31.875 = **393.125 kg**
- 7.5 % lies halfway between 5 % and 10 %, so the app takes the midpoint:
  - 28-day = (29.33 + 30.12) ÷ 2 = **29.73 MPa** *(Interpolated)*
  - 7-day = (18.23 + 18.12) ÷ 2 = **18.18 MPa** *(Interpolated)*
- 29.73 MPa is just below the 30 MPa M30 target.

---

## 6. What you see on screen (the 5 tabs)

| Tab | What it shows |
|---|---|
| 🧮 **Predict** | Sliders, the editable material table, and the predicted strength cards. |
| 📈 **Charts** | Strength vs CDA %, strength vs fibre %, 7-day vs 28-day bars, and a donut chart of the mix. |
| 📋 **Dataset** | The raw lab tables used by the app. |
| 📐 **Formulas & Method** | Every formula and how the prediction is made. |
| 🤖 **Model Comparison** | A simple machine-learning (linear regression) model, shown only for comparison. |

---

## 7. How the code is organised

```text
app.py               → The Streamlit web page (what the user sees)
src/calculations.py  → All the formulas (quantities, ratios, strength gain)
src/predictor.py     → The prediction logic (lookup + interpolation)
src/validation.py    → Checks that the inputs are correct
src/data_loader.py   → Reads the CSV data files
src/charts.py        → Draws the Plotly charts
src/evaluation.py    → Optional linear regression + leave-one-out testing
data/*.csv           → Lab results copied from the report
tests/               → 50 automatic tests (pytest)
```

**Tools used:** Python, Streamlit (web page), Pandas (tables), NumPy (maths and interpolation), Scikit-learn (regression), Plotly (charts), Pytest (testing).

---

## 8. Why simple interpolation instead of AI?

- There are only **10 data points**. A big machine-learning model would just memorise them and could give confident but wrong answers.
- Interpolation is **honest and easy to check by hand**. Anyone can verify a number with a calculator.
- A linear regression model is still included in its own tab, so the two methods can be compared. Its error (LOOCV MAE) is about **1.4 MPa** for 28-day and **1.7 MPa** for 7-day.

---

## 9. Limitations (what the app cannot do)

- It cannot predict outside **0–20 % CDA** or **0–2 % fibre**.
- It cannot predict fibre mixes at any CDA % other than **10 %**.
- Fibre mixes have **no real 7-day data**. The 7-day value shown for them is an **estimate** and is labelled that way.
- Water, aggregates and binder were never changed in the lab, so changing them gives **no prediction**.
- It is for **study and research only**. Real construction needs real laboratory tests (IS 456 / IS 516).

---

## 10. How to run it

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open **http://localhost:8501** in your browser.

To run the tests: `python -m pytest -v`

---

## 11. One-line summary

> **A Streamlit app that predicts the 7-day and 28-day strength of eco-friendly M30 concrete made with cow dung ash and palmyra fibre, using real lab results and simple, transparent interpolation, and clearly saying where every number came from.**
