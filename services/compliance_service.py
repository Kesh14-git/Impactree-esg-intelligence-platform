
def check_compliance(question, evidence_records):
    """
    Basic evidence-based disclosure assessment.

    Missing evidence is not automatically non-compliance.
    """

    question = question.strip()

    if not question:
        raise ValueError("A disclosure question is required.")

    matching_evidence = []

    question_words = {
        word.lower().strip(".,?!")
        for word in question.split()
        if len(word) > 2
    }

    for record in evidence_records:

        content = " ".join([
            str(record.get("metric") or ""),
            str(record.get("raw_text") or "")
        ]).lower()

        evidence_words = set(content.split())

        overlap = question_words.intersection(
            evidence_words
        )

        if overlap:
            matching_evidence.append({
                "metric": record.get("metric"),
                "value": record.get("value"),
                "unit": record.get("unit"),
                "year": record.get("year"),
                "facility": record.get("facility"),
                "source_type": record.get("source_type"),
                "source_reference": record.get(
                    "source_reference"
                )
            })

    if matching_evidence:

        return {
            "status": "evidence_available",
            "compliance_conclusion": "not_determined",
            "message": (
                "Relevant evidence was found. "
                "Further framework and applicability checks "
                "are required before determining compliance."
            ),
            "question": question,
            "evidence_count": len(matching_evidence),
            "evidence": matching_evidence
        }

    return {
        "status": "evidence_missing",
        "compliance_conclusion": "not_determined",
        "message": (
            "No matching evidence was found in the uploaded "
            "documents. This does not establish non-compliance."
        ),
        "question": question,
        "evidence_count": 0,
        "evidence": []
    }
