

import json
import math
from pathlib import Path
from uuid import uuid4
from datetime import date


# Store emission factors persistently
DATABASE_DIR = Path("database")
DATABASE_DIR.mkdir(exist_ok=True)

FACTOR_FILE = DATABASE_DIR / "emission_factors.json"


def load_factors():
    """Load registered emission factors."""

    if not FACTOR_FILE.exists():
        return []

    with open(FACTOR_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_factors(factors):
    """Save emission factors to the database file."""

    with open(FACTOR_FILE, "w", encoding="utf-8") as file:
        json.dump(factors, file, indent=4)


def get_reporting_dates(period_type, reporting_period):
    """Convert calendar-year or financial-year input into dates."""

    if period_type == "calendar_year":
        year = int(reporting_period)

        return date(year, 1, 1), date(year, 12, 31)

    elif period_type == "financial_year":
        parts = reporting_period.split("-")

        if len(parts) != 2:
            raise ValueError(
                "Financial year must be formatted as YYYY-YY. "
                "Example: 2024-25."
            )

        start_year = int(parts[0])
        end_suffix = int(parts[1])

        if not (0 <= end_suffix <= 99):
            raise ValueError("Invalid financial year.")

        end_year = (start_year // 100) * 100 + end_suffix

        if end_year != start_year + 1:
            raise ValueError("Invalid financial year.")

        return date(start_year, 4, 1), date(end_year, 3, 31)

    else:
        raise ValueError(
            "Period type must be calendar_year or financial_year."
        )


def register_emission_factor(factor):
    """Register a traceable emission factor."""

    required_fields = [
        "activity",
        "scope",
        "value",
        "unit",
        "valid_from",
        "valid_to",
        "source_name",
        "source_reference",
        "version"
    ]

    for field in required_fields:
        if field not in factor or factor[field] in [None, ""]:
            raise ValueError(f"Missing required field: {field}")

    if factor["scope"] not in ["Scope 1", "Scope 2", "Scope 3"]:
        raise ValueError("Invalid emissions scope.")

    if factor["scope"] == "Scope 2":
        if factor.get("method") not in [
            "location-based",
            "market-based"
        ]:
            raise ValueError(
                "Scope 2 factors require a valid method."
            )
    else:
        factor["method"] = None

    try:
        factor_value = float(factor["value"])

        if factor_value < 0 or not math.isfinite(factor_value):
            raise ValueError()

        start_date = date.fromisoformat(factor["valid_from"])
        end_date = date.fromisoformat(factor["valid_to"])

        if end_date < start_date:
            raise ValueError()

    except (ValueError, TypeError):
        raise ValueError(
            "Invalid factor value or applicability dates."
        )

    factors = load_factors()

    # Prevent duplicate factor registration
    duplicate_fields = [
        "activity",
        "scope",
        "method",
        "value",
        "unit",
        "valid_from",
        "valid_to",
        "source_name",
        "source_reference",
        "version"
    ]

    for existing in factors:
        if all(
            existing.get(field) == factor.get(field)
            for field in duplicate_fields
        ):
            raise ValueError(
                "This emission factor is already registered."
            )

    new_factor = {
        "factor_id": str(uuid4()),
        **factor
    }

    factors.append(new_factor)
    save_factors(factors)

    return new_factor


def list_emission_factors():
    """Return all registered emission factors."""

    return load_factors()


def find_applicable_factor(
    activity,
    scope,
    period_type,
    reporting_period,
    method=None
):
    """Find exactly one factor covering the reporting period."""

    period_start, period_end = get_reporting_dates(
        period_type,
        reporting_period
    )

    factors = load_factors()
    matches = []

    for factor in factors:
        if factor["activity"].strip().lower() != activity.strip().lower():
            continue

        if factor["scope"] != scope:
            continue

        if factor.get("method") != method:
            continue

        factor_start = date.fromisoformat(factor["valid_from"])
        factor_end = date.fromisoformat(factor["valid_to"])

        if factor_start <= period_start and factor_end >= period_end:
            matches.append(factor)

    if len(matches) == 0:
        raise LookupError(
            "No emission factor covers the requested "
            "activity, scope and complete reporting period."
        )

    if len(matches) > 1:
        raise LookupError(
            "Multiple emission factors match. "
            "Manual factor selection is required."
        )

    return matches[0]
