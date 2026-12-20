"""Optional linear-regression comparison, evaluated with leave-one-out CV.

Only measured values are used as labels; the ratio-based 7-day estimates are
never used for training. With 5-10 data points these numbers describe how well a
straight line fits this small dataset - they are not a general accuracy claim.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import LeaveOneOut

from . import data_loader


@dataclass
class ModelResult:
    name: str
    target: str
    features: list[str]
    n_samples: int
    mae: float
    rmse: float
    coefficients: dict[str, float]
    intercept: float
    model: LinearRegression
    loo_table: pd.DataFrame


def _loocv(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    preds = np.empty_like(y, dtype=float)
    for train, test in LeaveOneOut().split(X):
        preds[test] = LinearRegression().fit(X[train], y[train]).predict(X[test])
    return preds


def _fit(name: str, df: pd.DataFrame, features: list[str], target: str) -> ModelResult:
    df = df.dropna(subset=[target]).reset_index(drop=True)
    X, y = df[features].to_numpy(float), df[target].to_numpy(float)
    preds = _loocv(X, y)
    err = preds - y
    model = LinearRegression().fit(X, y)
    table = df[[*features, target]].copy()
    if "source" in df:
        table.insert(0, "source", df["source"])
    table["loo_prediction"] = preds.round(2)
    table["error"] = err.round(2)
    return ModelResult(
        name=name,
        target=target,
        features=features,
        n_samples=len(y),
        mae=float(np.mean(np.abs(err))),
        rmse=float(np.sqrt(np.mean(err**2))),
        coefficients=dict(zip(features, model.coef_.astype(float))),
        intercept=float(model.intercept_),
        model=model,
        loo_table=table,
    )


def build_models() -> dict[str, ModelResult]:
    data = data_loader.load_datasets()
    cda = data["cda_strength"].assign(source="Table 7.2")
    fib = data["fibre_strength"].assign(source="Table 7.5")

    # 7-day: only Table 7.2 has measured 7-day values; fibre is constant (0) there,
    # so it is not used as a feature.
    m7 = _fit("Linear regression (7-day)", cda, ["cda_percent"], "strength_7_days")

    # 28-day: all 10 measured cubes. Both 0/0 controls (32.67 and 33.41) are kept
    # as separate measurements from the two series.
    both = pd.concat([cda, fib], ignore_index=True)
    m28 = _fit("Linear regression (28-day)", both, ["cda_percent", "fibre_percent"], "strength_28_days")
    return {"7": m7, "28": m28}


def interpolation_loocv(xs, ys) -> dict:
    """Leave-one-out for interpolation on interior points only (no extrapolation)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    errors = []
    for i in range(1, len(xs) - 1):
        mask = np.arange(len(xs)) != i
        errors.append(float(np.interp(xs[i], xs[mask], ys[mask]) - ys[i]))
    e = np.asarray(errors)
    return {"n": len(e), "mae": float(np.mean(np.abs(e))), "rmse": float(np.sqrt(np.mean(e**2)))}


def regression_predict(models: dict[str, ModelResult], cda: float, fibre: float) -> dict[str, float]:
    return {
        "7": float(models["7"].model.predict(np.array([[cda]]))[0]),
        "28": float(models["28"].model.predict(np.array([[cda, fibre]]))[0]),
    }
