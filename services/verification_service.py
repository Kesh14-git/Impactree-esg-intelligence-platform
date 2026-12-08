
from collections import defaultdict
import math


def normalize_text(value):
    """Normalize text for reliable evidence comparison."""
    if value is None:
        return ""

    return " ".join(str(value).strip().lower().split())


def detect_conflicts(evidence_records):
    """
    Detect conflicting ESG values for the same metric,
    reporting year, facility and unit.

    Does not select one source over another.
    """

    grouped_evidence = defaultdict(list)

    # Group comparable structured evidence
    for record in evidence_records:

        value = record.get("value")

        if value is None:
            continue

        try:
            numeric_value = float(value)
        except (ValueError, TypeError):
            continue

        if not math.isfinite(numeric_value):
            continue

        metric = normalize_text(record.get("metric"))
        year = normalize_text(record.get("year"))
        facility = normalize_text(record.get("facility"))
        unit = normalize_text(record.get("unit"))

        # All comparison fields are required
        if not all([metric, year, facility, unit]):
            continue

        comparison_key = (
            metric,
            year,
            facility,
            unit
        )

        grouped_evidence[comparison_key].append(record)

    conflicts = []

    # Compare values within each group
    for key, records in grouped_evidence.items():

        distinct_values = {
            float(record["value"])
            for record in records
        }

        if len(distinct_values) > 1:

            conflicts.append({
                "metric": records[0].get("metric"),
                "year": records[0].get("year"),
                "facility": records[0].get("facility"),
                "unit": records[0].get("unit"),
                "status": "conflict_detected",
                "message": (
                    "Different values were reported "
                    "for the same ESG metric."
                ),
                "requires_manual_review": True,
                "evidence": [
                    {
                        "value": record.get("value"),
                        "source_type": record.get("source_type"),
                        "source_reference": record.get(
                            "source_reference"
                        ),
                        "raw_text": record.get("raw_text")
                    }
                    for record in records
                ]
            })

    return {
        "total_evidence_checked": len(evidence_records),
        "total_conflicts": len(conflicts),
        "conflicts": conflicts
    }
