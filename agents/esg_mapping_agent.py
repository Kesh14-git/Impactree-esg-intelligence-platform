

import re
import time

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from agents.registry import registry


ESG_SYNONYMS = {
    "water": ["water consumption", "water usage", "water withdrawal"],
    "electricity": ["power consumption", "electricity usage", "energy"],
    "renewable": ["clean energy", "green energy", "renewable power"],
    "waste": ["waste generated", "waste production"],
    "recycled": ["recycling", "recycled waste"],
    "employees": ["employee headcount", "workforce", "staff"],
    "diesel": ["diesel consumption", "fuel usage"],
    "gas": ["natural gas", "gas consumption"],
    "emissions": ["carbon emissions", "greenhouse gas emissions", "GHG"]
}


def expand_question(question):
    """Expand common ESG terms."""

    expanded_terms = [question]
    question_lower = question.lower()

    for keyword, synonyms in ESG_SYNONYMS.items():
        if keyword in question_lower:
            expanded_terms.extend(synonyms)

    return " ".join(expanded_terms)


def normalize_text(value):
    """Normalize text for comparison."""

    return re.sub(r"[^a-z0-9 ]", " ", str(value).lower()).strip()


def get_requested_year(question):
    """Identify a reporting year mentioned in the question."""

    match = re.search(r"\b20\d{2}\b", question)

    return int(match.group()) if match else None


def get_requested_facility(question, evidence_records):
    """Identify a facility mentioned in the question."""

    question_text = normalize_text(question)

    facilities = {
        item.get("facility")
        for item in evidence_records
        if item.get("facility")
        and item.get("facility").lower() != "all facilities"
    }

    for facility in facilities:
        facility_text = normalize_text(facility)
        facility_words = set(facility_text.split())

        # Match distinctive facility words such as Chennai.
        if facility_words and facility_words.intersection(
            set(question_text.split())
        ):
            return facility

    return None


def map_question_to_evidence(
    question,
    evidence_records,
    threshold=0.12
):
    """Map an ESG questionnaire question to supporting evidence."""

    agent_name = "ESG Mapping"
    start_time = time.perf_counter()

    registry.update_status(agent_name, "running")

    try:
        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        requested_year = get_requested_year(question)

        requested_facility = get_requested_facility(
            question,
            evidence_records
        )

        candidates = [
            item for item in evidence_records
            if item.get("metric") is not None
            and item.get("value") is not None
        ]

        # Filter by reporting year when specified.
        if requested_year is not None:
            candidates = [
                item for item in candidates
                if item.get("year") == requested_year
            ]

        # Filter by facility when identified.
        if requested_facility is not None:
            candidates = [
                item for item in candidates
                if normalize_text(item.get("facility", ""))
                == normalize_text(requested_facility)
            ]

        if not candidates:
            result = {
                "question": question,
                "status": "not_found",
                "answer": None,
                "top_matches": [],
                "filters_applied": {
                    "year": requested_year,
                    "facility": requested_facility
                },
                "message": "No evidence found for the requested period or facility."
            }

        else:
            documents = [
                (
                    f"{item.get('metric', '')} "
                    f"{item.get('unit', '')} "
                    f"{item.get('facility', '')} "
                    f"{item.get('raw_text', '')}"
                )
                for item in candidates
            ]

            expanded_question = expand_question(question)

            word_vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                sublinear_tf=True
            )

            word_matrix = word_vectorizer.fit_transform(
                documents + [expanded_question]
            )

            word_scores = cosine_similarity(
                word_matrix[-1],
                word_matrix[:-1]
            )[0]

            char_vectorizer = TfidfVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 5),
                sublinear_tf=True
            )

            char_matrix = char_vectorizer.fit_transform(
                documents + [expanded_question]
            )

            char_scores = cosine_similarity(
                char_matrix[-1],
                char_matrix[:-1]
            )[0]

            combined_scores = (
                0.65 * word_scores + 0.35 * char_scores
            )

            ranked_indices = combined_scores.argsort()[::-1]

            top_matches = []

            for index in ranked_indices[:3]:
                score = float(combined_scores[index])

                if score < threshold:
                    continue

                item = candidates[index]

                top_matches.append({
                    "metric": item["metric"],
                    "value": item["value"],
                    "unit": item["unit"],
                    "year": item["year"],
                    "facility": item["facility"],
                    "source_type": item["source_type"],
                    "source_reference": item["source_reference"],
                    "similarity_score": round(score, 4)
                })

            if not top_matches:
                result = {
                    "question": question,
                    "status": "not_found",
                    "answer": None,
                    "top_matches": [],
                    "filters_applied": {
                        "year": requested_year,
                        "facility": requested_facility
                    },
                    "message": "No sufficiently relevant evidence found."
                }

            else:
                result = {
                    "question": question,
                    "status": "matched",
                    "answer": top_matches[0],
                    "top_matches": top_matches,
                    "filters_applied": {
                        "year": requested_year,
                        "facility": requested_facility
                    },
                    "match_method": "TF-IDF word and character similarity"
                }

        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "completed")

        registry.log_execution(
            agent_name=agent_name,
            status="success",
            input_data={
                "question": question,
                "evidence_count": len(evidence_records)
            },
            output_data={
                "status": result["status"],
                "matches": len(result.get("top_matches", []))
            },
            duration_ms=round(duration, 2)
        )

        return result

    except Exception as error:
        duration = (time.perf_counter() - start_time) * 1000

        registry.update_status(agent_name, "failed")

        registry.log_execution(
            agent_name=agent_name,
            status="failed",
            input_data={"question": question},
            error=str(error),
            duration_ms=round(duration, 2)
        )

        raise
