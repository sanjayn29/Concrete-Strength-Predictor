# Concrete Strength Predictor: Interview Questions & Answers

Questions an interviewer or viva panel is likely to ask about this project, with clear answers. They are grouped from basic to advanced.

---

## Part A: Project overview

### Q1. Tell me about your project in 30 seconds.
**A.** I built a Streamlit web app that predicts the 7-day and 28-day compressive strength of M30 concrete. In this concrete, part of the cement is replaced with cow dung ash and palmyra fibre is added. The predictions come from real lab results in our research report. For mixes between tested points, I use piecewise linear interpolation. Every result is labelled as experimental, interpolated or estimated, so the user always knows how reliable it is.

### Q2. What problem does it solve?
**A.** Cement production releases a lot of CO₂. Cow dung ash is an agricultural waste that can partly replace cement, and palmyra fibre is a natural fibre that helps control cracks. Both change the strength of the concrete. The lab only tested a few fixed mixes, so an engineer could not easily see the strength of a mix in between. This app gives a quick, honest strength estimate for any mix inside the tested range.

### Q3. What are the inputs and outputs?
**A.**
- **Inputs:** CDA replacement % (0–20), palmyra fibre % (0–2). Material quantities in kg/m³ can also be edited.
- **Outputs:** 7-day and 28-day compressive strength, each with a source label. The app also shows the 7→28-day strength gain, the water/binder and water/cement ratios, the cement saved, and a comparison with the 30 MPa M30 target.

### Q4. What technologies did you use and why?
**A.**
- **Python:** simple, and strong for data work.
- **Streamlit:** turns a Python script into a web app without writing HTML or a backend.
- **Pandas:** reads and handles the CSV data tables.
- **NumPy:** `np.interp` does the linear interpolation.
- **Scikit-learn:** a linear regression model, used for comparison.
- **Plotly:** interactive charts.
- **Pytest:** 50 automated tests.

There is no database, server or external API. It runs locally with one command.

### Q5. Where does your data come from?
**A.** From our research report, mainly **Table 7.2** (CDA-only mixes, 7 and 28 days) and **Table 7.5** (10 % CDA + fibre mixes, 28 days only). I copied the values into CSV files and documented the table and page number of every value in `DATA_SOURCES.md`. No value was invented, smoothed or filled in.

---

## Part B: Civil engineering concepts

### Q6. What is M30 concrete?
**A.** Concrete designed to reach a characteristic compressive strength of **30 N/mm² (MPa) at 28 days**. Our base mix is 425 kg cement, 191 kg water, 659 kg fine aggregate and 1131 kg coarse aggregate per m³, designed to IS 10262:2019.

### Q7. What is compressive strength and how is it measured?
**A.** It is the maximum crushing load the concrete can take per unit area. A 150 mm cube is crushed in a testing machine (IS 516), and strength = load ÷ area. The area is 150 × 150 = 22,500 mm², so f = P × 1000 / 22,500, with P in kN. The reported value is the average of several cubes.

### Q8. Why measure at both 7 and 28 days?
**A.** Concrete keeps gaining strength as the cement hydrates. The 7-day value is an early check. The 28-day value is the standard design strength. The app also shows the gain between them: (f₂₈ − f₇) / f₇ × 100.

### Q9. How is CDA different from fibre in the mix design?
**A.** **CDA replaces** cement **by mass**: CDA = 425 × CDA % / 100, and cement = 425 − CDA, so the total binder stays at 425 kg/m³. **Fibre is added** **by volume** on top of the mix: fibre (kg) = 1530 × fibre % / 100, where 1530 kg/m³ is the fibre density. Nothing else changes when fibre is added.

### Q10. What is the difference between water/cement and water/binder ratio?
**A.** w/c = water ÷ cement only. w/b = water ÷ (cement + CDA). At 10 % CDA, w/b = 191 / 425 = **0.45**, but w/c = 191 / 382.5 = **0.499**. The report called 0.45 the "water-cement ratio", but it is really the water-binder ratio, so the app shows both separately.

### Q11. What did the experiments show?
**A.**
- More CDA leads to lower compressive strength: 32.67 → 25.39 MPa at 28 days (0 → 20 %).
- More fibre (at 10 % CDA) also lowers compressive strength: 30.24 → 23.26 MPa (0.5 → 2 %).
- But fibre **improves** split tensile strength (up to 10.67 MPa) and flexural strength (2.86 → 3.87 MPa), because fibres bridge cracks.

### Q12. Does any mix meet the M30 target?
**A.** At 28 days, 0 % CDA (32.67) and 10 % CDA (30.12) are above 30 MPa, and 0.5 % fibre at 10 % CDA (30.24) is just above it. 5 % CDA (29.33) is slightly below. The app shows this comparison numerically, but real acceptance needs lab testing to IS 456 / IS 516.

---

## Part C: Prediction method

### Q13. How does your app predict strength?
**A.** It uses **piecewise linear interpolation**:
1. If the mix was tested, it returns the **exact measured value**.
2. If the mix lies between two tested mixes, it draws a **straight line** between them and reads off the value.
3. If the mix was never tested and is not between two tested points, it **refuses to predict**.

### Q14. Give an example of interpolation.
**A.** For 7.5 % CDA with no fibre: 7.5 lies halfway between 5 % (29.33 MPa) and 10 % (30.12 MPa), so the 28-day strength = (29.33 + 30.12) / 2 = **29.73 MPa**. The 7-day strength in the same way = (18.23 + 18.12) / 2 = **18.18 MPa**.

The general formula is: y = y₁ + (x − x₁) × (y₂ − y₁) / (x₂ − x₁)

### Q15. Why did you choose interpolation instead of a machine-learning model?
**A.** There are only **10 data points** (5 CDA + 5 fibre). A complex model like a random forest or neural network would just memorise them and could give confident but wrong answers. Interpolation:
- never goes beyond the measured data,
- is fully transparent, since anyone can check it with a calculator,
- is honest about where every number comes from.

I still included linear regression in a separate tab so the two methods can be compared.

### Q16. Why can't the app predict for 15 % CDA with 1 % fibre?
**A.** Fibre was only tested at **10 % CDA**. No fibre mix exists at 15 % CDA, so any number would be a pure guess. The app shows an "unsupported mix" warning and offers a button to switch to 10 % CDA.

### Q17. Why is the 7-day strength for fibre mixes called "estimated"?
**A.** Table 7.5 has **only 28-day results** for fibre mixes. As an optional feature, the app estimates 7-day strength by multiplying the 28-day value by the 7/28-day ratio of the 10 % CDA mix: 18.12 / 30.12 = **0.6016**. For example, at 1 % fibre: 28.67 × 0.6016 ≈ **17.25 MPa**. This is a modelling assumption, not from the report. It is clearly labelled "Not Experimentally Validated" and the user can switch it off.

### Q18. Why don't you extrapolate beyond 20 % CDA or 2 % fibre?
**A.** Outside the tested range, the material could behave very differently. Strength could drop sharply, for example. A straight line could be badly wrong there. It is safer to say "not tested" than to give a misleading number.

### Q19. What happens if the user changes water or aggregate quantities?
**A.** The lab never varied water, aggregates or the 425 kg/m³ binder. The app compares the entered quantities with the tested mix design. If anything differs (with a tolerance of 0.05 kg), it lists the differences and still shows the ratios and cement saving, but gives **no strength prediction**.

---

## Part D: Machine learning comparison

### Q20. What ML model did you use?
**A.** Two **linear regression** models from scikit-learn:
- **7-day model:** feature = CDA %, 5 samples (only Table 7.2 has 7-day data).
- **28-day model:** features = CDA % and fibre %, 10 samples.

### Q21. How did you evaluate it?
**A.** With **Leave-One-Out Cross-Validation (LOOCV)**. For each data point, I train on all the other points, predict the one left out, and measure the error.
- 7-day: MAE 1.69 MPa, RMSE 1.93 MPa
- 28-day: MAE 1.36 MPa, RMSE 1.56 MPa

### Q22. Why LOOCV and not a normal train-test split?
**A.** With only 5–10 samples, a train-test split would leave just 1–2 points for testing, and the result would depend heavily on which points were chosen. LOOCV uses every point as a test point once, so it makes the best use of very small data.

### Q23. Are those error numbers proof that the model is accurate?
**A.** No. With so few points, they only show how well a straight line fits *this* small dataset. They are not a general accuracy claim. That's why interpolation stays the default and regression is only for comparison.

### Q24. Did you train on the estimated 7-day values?
**A.** No. Only **measured** values are used as training labels. Training on my own estimates would be circular and would make the model look better than it is.

---

## Part E: Data quality and honesty

### Q25. Did you find any problems in the source data?
**A.** Yes, I documented 10 inconsistencies. The main ones:
1. The control mix (0 % CDA, 0 % fibre) is **32.67 MPa** in Table 7.2 but **33.41 MPa** in Table 7.5. I kept both as separate series.
2. There is no 10 % CDA / 0 % fibre cube in Table 7.5. So between 0 and 0.5 % fibre, I use 30.12 MPa from Table 7.2 as the starting point, and the app discloses this.
3. A chart in the report shows 23.53 MPa, but the table says 23.26 MPa. I used the table value.
4. The report says "w/c = 0.45", but it is actually the w/b ratio.
5. The report calls 10 % CDA "optimum", but 0 % CDA is actually the strongest. I made no optimum claim.

### Q26. How do you handle missing values?
**A.** The 7-day values in Table 7.5 are stored as **empty (null)**. I don't fill them with zeros or averages. The app shows them as "Unavailable", or as a clearly labelled estimate if the user turns that option on.

### Q27. Why is labelling each result important?
**A.** Each strength is tagged as **Experimental** (measured), **Interpolated** (between measured points), **Estimated** (based on an assumption) or **Unavailable**. This lets the user judge how much to trust the number. In engineering, a wrong number presented confidently is more dangerous than no number.

---

## Part F: Code and design

### Q28. Explain your project structure.
**A.**
- `app.py`: the Streamlit UI (5 tabs: Predict, Charts, Dataset, Formulas & Method, Model Comparison)
- `src/calculations.py`: all 8 formulas
- `src/predictor.py`: the `StrengthPredictor` class (lookup + interpolation)
- `src/validation.py`: input checks
- `src/data_loader.py`: loads the CSVs
- `src/charts.py`: Plotly charts
- `src/evaluation.py`: regression + LOOCV
- `tests/`: 50 pytest tests

I kept the logic in `src/` separate from the UI in `app.py`, so it can be tested without opening the web page.

### Q29. How does the predictor class work internally?
**A.** On start-up, `StrengthPredictor` loads both tables, sorts them, and stores the x-values (CDA % or fibre %) and the y-values (strengths) as NumPy arrays. `predict(cda, fibre)` then:
1. validates the inputs,
2. if fibre = 0, calls `_predict_cda_only` (Table 7.2),
3. if fibre > 0 and CDA ≠ 10, returns an "unsupported" status,
4. otherwise calls `_predict_with_fibre` (Table 7.5).

It returns a `Prediction` dataclass with the status, the strengths, the label for each value, the method, the sources and any notes.

### Q30. How do you check whether an input matches a tested value exactly?
**A.** With `np.isclose(..., atol=1e-9)` instead of `==`, because floating-point numbers like 0.1 + 0.2 are not exactly 0.3. This avoids an exact tested value being wrongly labelled "Interpolated".

### Q31. What does validation check?
**A.** That inputs are numbers, finite (not NaN or infinity) and not booleans; that CDA is 0–20 % and fibre is 0–2 %; that quantities are not negative; and that water, cement and binder are greater than zero. Errors are collected and shown together instead of crashing the app.

### Q32. How did you test the project?
**A.** 50 automated pytest tests covering formulas, validation, the predictor and the app itself (using Streamlit's `AppTest`). Key test cases:

| Input | Expected |
|---|---|
| 0 % CDA, 0 % fibre | 19.81 / 32.67 MPa (measured) |
| 10 % CDA, 0 % fibre | 18.12 / 30.12 MPa, cement 382.5 kg |
| 10 % CDA, 1 % fibre | 28-day 28.67 (measured), 7-day ≈ 17.25 (estimated) |
| 7.5 % CDA, 0 % fibre | ≈ 18.18 / 29.73 MPa (interpolated) |
| 15 % CDA, 1 % fibre | unsupported warning |
| 25 % CDA, −1 % fibre | validation error |

### Q33. How does the app stay in sync when the user edits quantities instead of sliders?
**A.** The app uses Streamlit `session_state` with callbacks. Moving a slider recalculates the cement, CDA and fibre quantities. Editing CDA or fibre kg moves the sliders to the matching percentage: CDA % = CDA / (cement + CDA) × 100, and fibre % = fibre / 1530 × 100. With "Keep binder at 425" ticked, editing CDA automatically adjusts cement, and the other way round.

---

## Part G: Limitations and future work

### Q34. What are the limitations of your project?
**A.**
- Only 10 strength averages, with no individual cube results.
- Fibre was tested only at 10 % CDA and only at 28 days.
- Water, aggregates and binder were never varied.
- Straight-line interpolation assumes the behaviour is linear between tested points.
- The two control results differ by 0.74 MPa, which shows there is some batch-to-batch variation.
- It is for academic use only and does not replace lab testing.

### Q35. How would you improve it?
**A.**
- Test fibre at other CDA levels (5 %, 15 %) and at 7 days.
- Record individual cube loads so that uncertainty ranges can be shown.
- Add split tensile and flexural strength prediction (the data is already stored).
- With more data, try polynomial or Gaussian process models that give confidence intervals.

### Q36. How would you deploy it?
**A.** Push it to GitHub and deploy on **Streamlit Community Cloud**, which reads `requirements.txt` automatically. Docker, Render or Hugging Face Spaces would also work. No database is needed because the data is in CSV files.

---

## Part H: Tricky / behavioural questions

### Q37. Isn't this too simple? Why not use deep learning?
**A.** The right tool depends on the data. With 10 points, deep learning would overfit badly and could not be trusted. A simple, honest method that engineers can verify by hand is the correct choice here. I showed I understand ML by including a regression comparison with proper cross-validation, and by explaining why it isn't the default.

### Q38. What was the hardest part?
**A.** Handling inconsistent and missing data honestly. For example, the two different control values and the missing 7-day fibre results. I had to decide when to predict, when to estimate with a clear label, and when to refuse. I also documented every decision.

### Q39. What did you learn from this project?
**A.** How to turn research results into a usable tool. I also learned to be careful about the limits of small datasets, to separate the logic from the UI so it can be tested, and that being transparent about where a number comes from matters as much as the number itself.

### Q40. If the user enters 12 % CDA with no fibre, what will the app show?
**A.** 12 % lies between 10 % and 15 %, so it interpolates:
- 28-day = 30.12 + (12 − 10) × (27.46 − 30.12) / 5 = 30.12 − 1.064 = **29.06 MPa**
- 7-day = 18.12 + 2 × (16.67 − 18.12) / 5 = 18.12 − 0.58 = **17.54 MPa**

Both are labelled "Interpolated", and the 28-day value is shown as below the 30 MPa M30 target.
