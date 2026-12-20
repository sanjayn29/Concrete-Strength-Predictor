"""Mix-design and strength formulas used by the dashboard.

Every constant below comes from the research report
("kk final book.pdf"); the page/table reference is given next to it.
"""

from __future__ import annotations

import math
from typing import Iterable

# --- Constants from the report -------------------------------------------
BASE_CEMENT_KG = 425.0          # Table 4.8 (p.22): M30 base mix cement, kg/m3
BASE_WATER_KG = 191.0           # Table 4.8
BASE_FINE_AGGREGATE_KG = 659.0  # Table 4.8
BASE_COARSE_AGGREGATE_KG = 1131.0  # Table 4.8
FIBRE_DENSITY_KG_M3 = 1530.0    # Table 4.7 (p.21): 1.53 g/cm3
CUBE_SIDE_MM = 150.0            # Section 6.1.1 (p.28): 150 mm cubes
M30_CHARACTERISTIC_MPA = 30.0   # M30 grade designation (fck = 30 N/mm2)
CONCRETE_GRADE = "M30"


def _finite(value: float, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be a number.") from exc
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number.")
    return number


# Formula 1 -----------------------------------------------------------------
def cda_quantity(cda_percent: float, base_cement: float = BASE_CEMENT_KG) -> float:
    """CDA quantity (kg/m3) = base cement x CDA% / 100 (replacement by mass)."""
    return _finite(base_cement, "Base cement") * _finite(cda_percent, "CDA %") / 100.0


# Formula 2 -----------------------------------------------------------------
def cement_quantity(cda_percent: float, base_cement: float = BASE_CEMENT_KG) -> float:
    """Remaining cement (kg/m3) = base cement - CDA quantity."""
    return _finite(base_cement, "Base cement") - cda_quantity(cda_percent, base_cement)


# Formula 3 -----------------------------------------------------------------
def fibre_quantity(fibre_percent: float, density: float = FIBRE_DENSITY_KG_M3) -> float:
    """Fibre quantity (kg/m3) = fibre density x fibre volume% / 100 (addition by volume)."""
    return _finite(density, "Fibre density") * _finite(fibre_percent, "Fibre %") / 100.0


# Formula 4 -----------------------------------------------------------------
def water_binder_ratio(water_kg: float, cement_kg: float, cda_kg: float) -> float:
    """w/b = water / (cement + CDA). Raises ValueError if the binder is not positive."""
    binder = _finite(cement_kg, "Cement") + _finite(cda_kg, "CDA")
    if binder <= 0:
        raise ValueError("Total binder (cement + CDA) must be greater than zero.")
    return _finite(water_kg, "Water") / binder


def water_cement_ratio(water_kg: float, cement_kg: float) -> float:
    """w/c = water / remaining cement only (CDA excluded)."""
    cement = _finite(cement_kg, "Cement")
    if cement <= 0:
        raise ValueError("Cement quantity must be greater than zero.")
    return _finite(water_kg, "Water") / cement


# Formula 5 -----------------------------------------------------------------
def cube_area_mm2(side_mm: float = CUBE_SIDE_MM) -> float:
    side = _finite(side_mm, "Cube side")
    if side <= 0:
        raise ValueError("Cube side must be greater than zero.")
    return side * side


def compressive_strength_from_load(load_kn: float, side_mm: float = CUBE_SIDE_MM) -> float:
    """Section 6.1.1: strength (N/mm2) = P / A, with P converted from kN to N."""
    load = _finite(load_kn, "Load")
    if load < 0:
        raise ValueError("Load cannot be negative.")
    return load * 1000.0 / cube_area_mm2(side_mm)


# Formula 6 -----------------------------------------------------------------
def average_strength(specimen_strengths: Iterable[float]) -> float:
    values = [_finite(v, "Specimen strength") for v in specimen_strengths]
    if not values:
        raise ValueError("At least one specimen strength is required.")
    return sum(values) / len(values)


# Formula 7 -----------------------------------------------------------------
def strength_development_percent(strength_7: float | None, strength_28: float | None) -> float | None:
    """(f28 - f7) / f7 x 100. Returns None when either value is missing or f7 <= 0."""
    if strength_7 is None or strength_28 is None:
        return None
    try:
        s7, s28 = float(strength_7), float(strength_28)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(s7) and math.isfinite(s28)) or s7 <= 0:
        return None
    return (s28 - s7) / s7 * 100.0


# Formula 8 -----------------------------------------------------------------
def cement_reduction(cement_kg: float, base_cement: float = BASE_CEMENT_KG) -> tuple[float, float]:
    """Returns (reduction in kg/m3, reduction in % of the base cement)."""
    base = _finite(base_cement, "Base cement")
    if base <= 0:
        raise ValueError("Base cement must be greater than zero.")
    reduction = base - _finite(cement_kg, "Cement")
    return reduction, reduction / base * 100.0


def experimental_mix(cda_percent: float, fibre_percent: float) -> dict[str, float]:
    """Mix quantities (kg/m3) that the report's design rules give for these percentages."""
    return {
        "water": BASE_WATER_KG,
        "cement": cement_quantity(cda_percent),
        "fine_aggregate": BASE_FINE_AGGREGATE_KG,
        "coarse_aggregate": BASE_COARSE_AGGREGATE_KG,
        "cda_kg": cda_quantity(cda_percent),
        "fibre_kg": fibre_quantity(fibre_percent),
    }


def mix_indicators(quantities: dict[str, float]) -> dict[str, float]:
    """Ratios and savings for a set of quantities (kg/m3)."""
    reduction_kg, reduction_pct = cement_reduction(quantities["cement"])
    return {
        "water_binder_ratio": water_binder_ratio(
            quantities["water"], quantities["cement"], quantities["cda_kg"]
        ),
        "water_cement_ratio": water_cement_ratio(quantities["water"], quantities["cement"]),
        "cement_reduction_kg": reduction_kg,
        "cement_reduction_percent": reduction_pct,
    }
