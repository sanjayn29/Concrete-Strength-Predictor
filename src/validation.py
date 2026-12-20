"""Input validation for the dashboard and the predictor."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import calculations as calc

CDA_MIN, CDA_MAX = 0.0, 20.0      # Table 7.2 range
FIBRE_MIN, FIBRE_MAX = 0.0, 2.0   # Table 7.5 range

QUANTITY_LABELS = {
    "water": "Water",
    "cement": "Cement",
    "fine_aggregate": "Fine aggregate",
    "coarse_aggregate": "Coarse aggregate",
    "cda_kg": "CDA quantity",
    "fibre_kg": "Palmyra fibre quantity",
}

# kg/m3 tolerance when comparing entered quantities with the experimental mix
DEFAULT_TOLERANCE_KG = 0.05


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def extend(self, other: "ValidationResult") -> "ValidationResult":
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        return self


def to_number(value, name: str, result: ValidationResult) -> float | None:
    """Convert to a finite float, recording an error instead of raising."""
    if isinstance(value, bool):
        result.errors.append(f"{name} must be a number.")
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        result.errors.append(f"{name} must be a number.")
        return None
    if not math.isfinite(number):
        result.errors.append(f"{name} must be a finite number.")
        return None
    return number


def validate_percentages(cda_percent, fibre_percent) -> ValidationResult:
    result = ValidationResult()
    cda = to_number(cda_percent, "CDA replacement %", result)
    fibre = to_number(fibre_percent, "Palmyra fibre %", result)
    if cda is not None and not CDA_MIN <= cda <= CDA_MAX:
        result.errors.append(
            f"CDA replacement must be between {CDA_MIN:g}% and {CDA_MAX:g}% "
            f"(the tested range in Table 7.2); got {cda:g}%."
        )
    if fibre is not None and not FIBRE_MIN <= fibre <= FIBRE_MAX:
        result.errors.append(
            f"Palmyra fibre must be between {FIBRE_MIN:g}% and {FIBRE_MAX:g}% "
            f"(the tested range in Table 7.5); got {fibre:g}%."
        )
    return result


def validate_quantities(quantities: dict) -> ValidationResult:
    """Every quantity numeric and non-negative; water and binder positive."""
    result = ValidationResult()
    clean: dict[str, float] = {}
    for key, label in QUANTITY_LABELS.items():
        if key not in quantities:
            result.errors.append(f"{label} is missing.")
            continue
        number = to_number(quantities[key], label, result)
        if number is None:
            continue
        if number < 0:
            result.errors.append(f"{label} cannot be negative.")
        clean[key] = number
    if "water" in clean and clean["water"] <= 0:
        result.errors.append("Water quantity must be greater than zero.")
    if "cement" in clean and "cda_kg" in clean and clean["cement"] + clean["cda_kg"] <= 0:
        result.errors.append("Total binder (cement + CDA) must be greater than zero.")
    if "cement" in clean and clean["cement"] <= 0:
        result.errors.append("Cement quantity must be greater than zero.")
    return result


def compare_with_experimental_mix(
    cda_percent: float,
    fibre_percent: float,
    quantities: dict,
    tolerance: float = DEFAULT_TOLERANCE_KG,
) -> list[str]:
    """List every way the entered quantities depart from the tested mix design.

    An empty list means the quantities match the mix the report tested for these
    percentages (Tables 4.9 / 4.10 design rules).
    """
    expected = calc.experimental_mix(cda_percent, fibre_percent)
    deviations: list[str] = []
    for key, label in QUANTITY_LABELS.items():
        entered = float(quantities[key])
        if abs(entered - expected[key]) > tolerance:
            deviations.append(
                f"{label}: entered {entered:.2f} kg/m³, the tested mix uses {expected[key]:.2f} kg/m³."
            )
    binder = float(quantities["cement"]) + float(quantities["cda_kg"])
    if abs(binder - calc.BASE_CEMENT_KG) > tolerance:
        deviations.append(
            f"Cement + CDA = {binder:.2f} kg/m³, but every tested mix keeps the binder at "
            f"{calc.BASE_CEMENT_KG:.0f} kg/m³."
        )
    return deviations


def validate_inputs(cda_percent, fibre_percent, quantities: dict | None = None) -> ValidationResult:
    """Full validation. Quantities are optional (default mode derives them)."""
    result = validate_percentages(cda_percent, fibre_percent)
    if quantities is not None:
        result.extend(validate_quantities(quantities))
    return result
