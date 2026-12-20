# Data sources

All values come from the project report *"Experimental Investigation on Strength and Flexural Behaviour of Concrete Incorporating Cow Dung Ash and Palmyra Fibre with Scanning Electron Microscope Analysis"* (`kk final book.pdf`). Page numbers are the printed page numbers in the report. The PDF page number is given in brackets.

No value was generated, smoothed or filled in.

## Files used for prediction

| File | Source | Page | Notes |
|---|---|---|---|
| `data/cda_mix.csv` | Table 4.9, Mix proportion for CDA concrete mix | 23 (PDF 35) | C1–C5, CDA 0–20 % |
| `data/fibre_mix.csv` | Table 4.10, Mix proportion for CDA and Palmyra fibre concrete mix | 24 (PDF 36) | M1–M5, 10 % CDA, fibre 0–2 % |
| `data/cda_strength.csv` | Table 7.2, Compressive strength of CDA concrete cube | 34 (PDF 46) | 7-day and 28-day |
| `data/fibre_strength.csv` | Table 7.5, Compressive strength of CDA and Palmyra fibre concrete cube | 41 (PDF 53) | 28-day only |

## Supporting references

| Item | Source | Page |
|---|---|---|
| Base mix 191 / 425 / 659 / 1131 kg/m³, w/c 0.45 | Table 4.8, Section 4.8 (IS 10262:2019) | 22 |
| CDA preparation, density 1.53 g/cm³, 69.8 % silica | Section 4.6, Table 4.5 | 19–20 |
| Fibre length 50 mm, density 1.53 g/cm³ | Section 4.7, Table 4.7 | 21–22 |
| Compressive strength = Load / Area, 150 mm cube, IS 516 | Section 6.1.1 | 28 |
| Slump 65 → 12 mm with fibre 0 → 2 % | Table 7.1 | 33 |

## Stored but not used for prediction

`data/other_strength_tests.csv`: split tensile results (Tables 7.3 p.36 and 7.6 p.43) and flexural results (Tables 7.4 p.39 and 7.7 p.46). They are never used as compressive strength labels.

## Missing values

- Table 7.5 has **no 7-day results**. `strength_7_days` is empty (null) for all five rows. The abstract says fibre specimens were tested at 7 and 28 days, but the results chapter only reports 28-day values.
- Failure loads for individual cubes are not reported (only averages), so Formula 5 (P/A) cannot be applied to the dataset. It is implemented and documented only as the method behind the reported averages.

## Inconsistencies found in the report

| # | Observation | How it is handled |
|---|---|---|
| 1 | The 0 % CDA / 0 % fibre control is **32.67 MPa** in Table 7.2 but **33.41 MPa** in Table 7.5. | The two are kept as separate series. 33.41 is not treated as mix M1, which has 10 % CDA. |
| 2 | Table 7.5 lists the control as 0 % CDA, while mix M1 in Table 4.10 is 10 % CDA with 0 % fibre. No 10 % CDA / 0 % fibre cube appears in Table 7.5. | For fibre between 0 and 0.5 %, the zero-fibre end point is 30.12 MPa from Table 7.2, and this is disclosed in the app. |
| 3 | Figure 7.11 labels the 2 % fibre bar **23.53 MPa**; Table 7.5 lists **23.26 MPa**. | The table value is used. |
| 4 | The Table 4.10 text calls 0.45 the "water-cement ratio", but 191 / 382.5 = 0.499. The value 0.45 is the **water-to-binder** ratio, 191 / (382.5 + 42.5). | The app shows both ratios separately. |
| 5 | The header of Table 7.7 says "Average Split tensile strength", but the table is flexural strength of prisms. | Stored as flexural. |
| 6 | The abstract lists fibre at 0, 0.5, 1 and 2 % and omits the 1.5 % mix that is tested. | All five tested levels are used. |
| 7 | The report calls 10 % CDA "optimum", but 0 % CDA is strongest. 10 % is only higher than 5 % at 28 days (30.12 vs 29.33). | No optimum claim is made. Values are reported as measured. |
| 8 | Split tensile values (8–10 MPa) are high relative to compressive strength (about 30 MPa) for normal concrete. | Not used. Noted for the authors to recheck. |
| 9 | Section 5.2 mentions "lightweight expanded clay aggregate", which is not part of any mix. | Ignored (appears to be a copy-paste remnant). |
| 10 | Table 4.5 (CDA) and Table 4.7 (fibre) both give density 1.53 g/cm³. | Fibre density 1530 kg/m³ is used because it reproduces the Table 4.10 fibre quantities exactly. |

## Replacement vs addition

- **CDA** replaces cement **by mass**: CDA kg = 425 × CDA % / 100 and cement = 425 − CDA kg. The total binder stays at 425 kg/m³.
- **Palmyra fibre** is **added by volume**: fibre kg = 1530 × vol % / 100. Water, aggregates and binder are unchanged.
