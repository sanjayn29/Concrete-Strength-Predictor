"""Load the experimental CSV files extracted from the research report."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

MIX_COLUMNS = [
    "mix_id", "cda_percent", "fibre_percent", "water", "cement",
    "fine_aggregate", "coarse_aggregate", "cda_kg", "fibre_kg",
]
STRENGTH_COLUMNS = [
    "specimen", "cda_percent", "fibre_percent", "strength_7_days", "strength_28_days",
]

# Where each dataset came from (printed page numbers of the report).
SOURCES = {
    "cda_mix": "Table 4.9 - Mix proportion for CDA concrete mix (p.23)",
    "fibre_mix": "Table 4.10 - Mix proportion for CDA and Palmyra fibre concrete mix (p.24)",
    "cda_strength": "Table 7.2 - Compressive strength of CDA concrete cube (p.34)",
    "fibre_strength": "Table 7.5 - Compressive strength of CDA and Palmyra fibre concrete cube (p.41)",
    "other_strength_tests": "Tables 7.3, 7.4, 7.6, 7.7 - split tensile and flexural (pp.36-46); not used for prediction",
}


def _read(name: str, columns: list[str]) -> pd.DataFrame:
    path = DATA_DIR / f"{name}.csv"
    df = pd.read_csv(path)
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name} is missing columns: {missing}")
    return df[columns]


@lru_cache(maxsize=None)
def _load_all() -> dict[str, pd.DataFrame]:
    return {
        "cda_mix": _read("cda_mix", MIX_COLUMNS),
        "fibre_mix": _read("fibre_mix", MIX_COLUMNS),
        "cda_strength": _read("cda_strength", STRENGTH_COLUMNS),
        "fibre_strength": _read("fibre_strength", STRENGTH_COLUMNS),
        "other_strength_tests": pd.read_csv(DATA_DIR / "other_strength_tests.csv"),
    }


def load_datasets() -> dict[str, pd.DataFrame]:
    """Return fresh copies so callers cannot mutate the cache."""
    return {k: v.copy() for k, v in _load_all().items()}


def combined_strength_table() -> pd.DataFrame:
    """Both compressive-strength series in one long table, with their source."""
    data = load_datasets()
    a = data["cda_strength"].assign(series="CDA only", source="Table 7.2")
    b = data["fibre_strength"].assign(series="CDA + Palmyra fibre", source="Table 7.5")
    return pd.concat([a, b], ignore_index=True)
