
from decimal import Decimal, InvalidOperation


VALID_SCOPES = ["Scope 1", "Scope 2", "Scope 3"]

VALID_SCOPE_2_METHODS = [
    "location-based",
    "market-based"
]


def calculate_emissions(
    activity_data,
    emission_factor
):
    """
    Calculate greenhouse gas emissions using
    deterministic activity-data multiplication.

    Emission factor must be expressed as:
    kg CO2e per activity unit.
    """

    # Validate scope
    scope = activity_data.get("scope")

    if scope not in VALID_SCOPES:
        raise ValueError(
            "Scope must be Scope 1, Scope 2 or Scope 3."
        )

    # Validate Scope 2 accounting method
    method = activity_data.get("method")

    if scope == "Scope 2":
        if method not in VALID_SCOPE_2_METHODS:
            raise ValueError(
                "Scope 2 requires location-based "
                "or market-based accounting."
            )

    # Validate activity quantity
    try:
        quantity = Decimal(
            str(activity_data["quantity"])
        )

        factor = Decimal(
            str(emission_factor["value"])
        )

    except (KeyError, InvalidOperation, TypeError):
        raise ValueError(
            "Valid numeric activity quantity and "
            "emission factor are required."
        )

    if not quantity.is_finite() or quantity < 0:
        raise ValueError(
            "Activity quantity must be a finite, "
            "non-negative number."
        )

    if not factor.is_finite() or factor < 0:
        raise ValueError(
            "Emission factor must be a finite, "
            "non-negative number."
        )

    # Validate units
    activity_unit = activity_data.get("unit")
    factor_unit = emission_factor.get("unit")

    expected_factor_unit = (
        f"kg CO2e/{activity_unit}"
    )

    if not activity_unit or factor_unit != expected_factor_unit:
        raise ValueError(
            f"Emission factor unit must be "
            f"'{expected_factor_unit}'."
        )

    # Require traceable emission factor information
    required_factor_fields = [
        "source_name",
        "source_reference",
        "version"
    ]

    for field in required_factor_fields:
        if not emission_factor.get(field):
            raise ValueError(
                f"Emission factor is missing '{field}'."
            )

    # Calculate emissions
    emissions_kg = quantity * factor
    emissions_tonnes = emissions_kg / Decimal("1000")

    result = {
        "status": "calculated",
        "scope": scope,
        "method": method if scope == "Scope 2" else None,
        "activity": activity_data.get("activity"),
        "quantity": float(quantity),
        "activity_unit": activity_unit,
        "emission_factor": float(factor),
        "emission_factor_unit": factor_unit,
        "emissions_kg_co2e": float(emissions_kg),
        "emissions_tonnes_co2e": float(emissions_tonnes),
        "reporting_year": activity_data.get("year"),
        "facility": activity_data.get("facility"),
        "emission_factor_source": {
            "name": emission_factor["source_name"],
            "reference": emission_factor["source_reference"],
            "version": emission_factor["version"]
        }
    }

    return result
