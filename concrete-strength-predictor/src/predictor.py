"""Piecewise-linear interpolation over the measured compressive strengths.

Mode A (fibre = 0)   : Table 7.2, CDA 0-20 %, both ages measured.
Mode B (fibre > 0)   : Table 7.5, only at 10 % CDA, 28-day only.
                       Zero-fibre anchor = 30.12 MPa from Table 7.2 (a different
                       experimental series - disclosed in the notes).
No extrapolation, and no prediction for untested combinations.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import data_loader
from .validation import validate_percentages

SUPPORTED_FIBRE_CDA = 10.0
ESTIMATE_LABEL = "Estimated 7-Day Strength — Not Experimentally Validated"

# Kinds of value
MEASURED = "measured"
INTERPOLATED = "interpolated"
ESTIMATED = "estimated"
UNAVAILABLE = "unavailable"

STATUS_OK = "ok"
STATUS_UNSUPPORTED = "unsupported"
STATUS_INVALID = "invalid"


@dataclass
class Prediction:
    status: str
    cda_percent: float | None = None
    fibre_percent: float | None = None
    strength_7: float | None = None
    strength_28: float | None = None
    kind_7: str = UNAVAILABLE
    kind_28: str = UNAVAILABLE
    method: str = ""
    sources: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    messages: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.status == STATUS_OK


def _is_close(a: float, b: float) -> bool:
    return bool(np.isclose(a, b, rtol=0, atol=1e-9))


def _matches_any(x: float, xs: np.ndarray) -> bool:
    return bool(np.any(np.isclose(xs, x, rtol=0, atol=1e-9)))


class StrengthPredictor:
    def __init__(self, cda_strength: pd.DataFrame | None = None, fibre_strength: pd.DataFrame | None = None):
        if cda_strength is None or fibre_strength is None:
            data = data_loader.load_datasets()
            cda_strength = data["cda_strength"] if cda_strength is None else cda_strength
            fibre_strength = data["fibre_strength"] if fibre_strength is None else fibre_strength

        cda = cda_strength.sort_values("cda_percent")
        self.cda_x = cda["cda_percent"].to_numpy(float)
        self.cda_7 = cda["strength_7_days"].to_numpy(float)
        self.cda_28 = cda["strength_28_days"].to_numpy(float)
        if np.isnan(self.cda_7).any() or np.isnan(self.cda_28).any():
            raise ValueError("Table 7.2 must have both 7-day and 28-day values.")

        idx = np.where(np.isclose(self.cda_x, SUPPORTED_FIBRE_CDA))[0]
        if len(idx) != 1:
            raise ValueError("Table 7.2 must contain exactly one 10 % CDA row.")
        self.ref_7 = float(self.cda_7[idx[0]])    # 18.12
        self.ref_28 = float(self.cda_28[idx[0]])  # 30.12
        self.ratio_7_28 = self.ref_7 / self.ref_28

        fib = fibre_strength[
            np.isclose(fibre_strength["cda_percent"], SUPPORTED_FIBRE_CDA)
            & (fibre_strength["fibre_percent"] > 0)
        ].sort_values("fibre_percent")
        self.fibre_measured_x = fib["fibre_percent"].to_numpy(float)
        # Zero-fibre anchor from Table 7.2 (cross-series) + Table 7.5 fibre rows
        self.fibre_x = np.concatenate([[0.0], self.fibre_measured_x])
        self.fibre_28 = np.concatenate([[self.ref_28], fib["strength_28_days"].to_numpy(float)])

    # ------------------------------------------------------------------
    def predict(self, cda_percent, fibre_percent, estimate_7_day: bool = True) -> Prediction:
        check = validate_percentages(cda_percent, fibre_percent)
        if not check.ok:
            return Prediction(status=STATUS_INVALID, messages=check.errors)

        cda, fibre = float(cda_percent), float(fibre_percent)
        if _is_close(fibre, 0.0):
            return self._predict_cda_only(cda)
        if not _is_close(cda, SUPPORTED_FIBRE_CDA):
            return Prediction(
                status=STATUS_UNSUPPORTED,
                cda_percent=cda,
                fibre_percent=fibre,
                messages=[
                    f"Unsupported mix combination: {cda:g}% CDA with {fibre:g}% Palmyra fibre. "
                    f"Fibre specimens were only tested at {SUPPORTED_FIBRE_CDA:g}% CDA (Table 7.5), "
                    "so no strength is predicted for this mix."
                ],
            )
        return self._predict_with_fibre(cda, fibre, estimate_7_day)

    # ------------------------------------------------------------------
    def _predict_cda_only(self, cda: float) -> Prediction:
        exact = _matches_any(cda, self.cda_x)
        kind = MEASURED if exact else INTERPOLATED
        return Prediction(
            status=STATUS_OK,
            cda_percent=cda,
            fibre_percent=0.0,
            strength_7=float(np.interp(cda, self.cda_x, self.cda_7)),
            strength_28=float(np.interp(cda, self.cda_x, self.cda_28)),
            kind_7=kind,
            kind_28=kind,
            method=(
                "Recorded experimental value (Table 7.2)" if exact
                else "Piecewise linear interpolation between neighbouring Table 7.2 results"
            ),
            sources=["Table 7.2"],
        )

    def _predict_with_fibre(self, cda: float, fibre: float, estimate_7_day: bool) -> Prediction:
        exact = _matches_any(fibre, self.fibre_measured_x)
        s28 = float(np.interp(fibre, self.fibre_x, self.fibre_28))
        notes: list[str] = []
        sources = ["Table 7.5"]
        if exact:
            method = "Recorded experimental value (Table 7.5)"
        else:
            method = "Piecewise linear interpolation between neighbouring fibre results"
            if fibre < self.fibre_measured_x.min():
                sources.append("Table 7.2 (zero-fibre reference)")
                notes.append(
                    f"Between 0% and {self.fibre_measured_x.min():g}% fibre the zero-fibre end point is "
                    f"{self.ref_28:.2f} MPa, the 10% CDA result from Table 7.2. That comes from a "
                    "different experimental series than the fibre specimens in Table 7.5."
                )

        if estimate_7_day:
            s7, kind_7 = s28 * self.ratio_7_28, ESTIMATED
            sources.append("Table 7.2 (7/28-day ratio)")
            notes.append(
                f"{ESTIMATE_LABEL}: 28-day value x {self.ref_7:.2f}/{self.ref_28:.2f} "
                f"(= {self.ratio_7_28:.4f}, the 7/28-day ratio of the 10% CDA mix). This ratio is a "
                "modelling assumption, not a formula from the report; fibre specimens were not tested at 7 days."
            )
        else:
            s7, kind_7 = None, UNAVAILABLE
            notes.append("7-day strength: experimental data unavailable for fibre specimens (Table 7.5 has 28-day only).")

        return Prediction(
            status=STATUS_OK,
            cda_percent=cda,
            fibre_percent=fibre,
            strength_7=s7,
            strength_28=s28,
            kind_7=kind_7,
            kind_28=MEASURED if exact else INTERPOLATED,
            method=method,
            sources=sources,
            notes=notes,
        )
