
import re


def extract_number(value):
    """Convert a numeric string into a number."""

    if value is None:
        return None

    value = str(value).strip().replace(",", "")

    try:
        number = float(value)

        if number.is_integer():
            return int(number)

        return number

    except ValueError:
        return None


def normalize_document_evidence(document):
    """
    Convert extracted document sections into
    structured ESG evidence records.
    """

    evidence_records = []
    extracted_sections = document.get("extracted_data", [])

    for section in extracted_sections:

        content = section.get("content", "").strip()

        if not content:
            continue

        # Identify the source location
        if "sheet" in section:
            source_reference = (
                f"{section['sheet']}, Row {section['row']}"
            )
            source_type = "excel"

        elif "page" in section:
            source_reference = f"Page {section['page']}"
            source_type = "pdf"

        else:
            source_reference = section.get(
                "reference", "Document section"
            )
            source_type = "word"

        # Excel rows contain values separated by |
        if source_type == "excel":

            values = [
                item.strip()
                for item in content.split("|")
            ]

            # Skip empty rows
            if not values:
                continue

            # Skip header rows
            if values[0].lower() in [
                "metric", "energy source"
            ]:
                continue

            # Map known column names to their values.
            # The sample workbook uses these columns.
            metric = values[0]
            numeric_value = (
                extract_number(values[1])
                if len(values) > 1 else None
            )

            unit = values[2] if len(values) > 2 else None
            year = (
                extract_number(values[3])
                if len(values) > 3 else None
            )
            facility = values[4] if len(values) > 4 else None

            evidence_records.append({
                "metric": metric,
                "value": numeric_value,
                "unit": unit,
                "year": year,
                "facility": facility,
                "source_type": source_type,
                "source_reference": source_reference,
                "raw_text": content,
                "confidence": 0.95 if numeric_value is not None else 0.5
            })

        else:
            # Preserve PDF and Word content as source evidence.
            # Do not invent structured numerical values.
            years = re.findall(r"\b20\d{2}\b", content)

            evidence_records.append({
                "metric": None,
                "value": None,
                "unit": None,
                "year": int(years[0]) if years else None,
                "facility": None,
                "source_type": source_type,
                "source_reference": source_reference,
                "raw_text": content,
                "confidence": 0.35
            })

    return {
        "filename": document.get("filename"),
        "total_evidence": len(evidence_records),
        "evidence": evidence_records
    }
