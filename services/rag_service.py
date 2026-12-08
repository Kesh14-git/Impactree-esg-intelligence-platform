
import hashlib
import json
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

DATABASE_DIR = Path("database/rag_store")
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

client = chromadb.PersistentClient(
    path=str(DATABASE_DIR)
)

collection = client.get_or_create_collection(
    name="esg_evidence",
    metadata={"description": "Uploaded ESG evidence"}
)

# Load the embedding model only when needed
_embedding_model = None


def get_embedding_model():
    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(
            "all-MiniLM-L6-v2"
        )

    return _embedding_model


# --------------------------------------------------
# TEXT PREPARATION
# --------------------------------------------------

def prepare_evidence_text(record):
    """Convert an evidence record into searchable text."""

    parts = [
        str(record.get("metric") or ""),
        str(record.get("value") or ""),
        str(record.get("unit") or ""),
        str(record.get("year") or ""),
        str(record.get("facility") or ""),
        str(record.get("raw_text") or "")
    ]

    return " ".join(parts).strip()


def create_evidence_id(record):
    """Generate a stable ID to avoid duplicate indexing."""

    identity = "|".join([
        str(record.get("metric") or ""),
        str(record.get("value") or ""),
        str(record.get("unit") or ""),
        str(record.get("year") or ""),
        str(record.get("facility") or ""),
        str(record.get("source_reference") or ""),
        str(record.get("raw_text") or "")
    ])

    return hashlib.sha256(
        identity.encode("utf-8")
    ).hexdigest()


# --------------------------------------------------
# INDEX ESG EVIDENCE
# --------------------------------------------------

def index_evidence(evidence_records):
    """Generate embeddings and store evidence in ChromaDB."""

    if not evidence_records:
        return {
            "indexed": 0,
            "message": "No evidence records provided."
        }

    documents = []
    embeddings = []
    ids = []
    metadatas = []

    model = get_embedding_model()

    for record in evidence_records:

        text = prepare_evidence_text(record)

        if not text:
            continue

        evidence_id = create_evidence_id(record)

        embedding = model.encode(text).tolist()

        metadata = {
            "metric": str(record.get("metric") or ""),
            "value": str(record.get("value") or ""),
            "unit": str(record.get("unit") or ""),
            "year": str(record.get("year") or ""),
            "facility": str(record.get("facility") or ""),
            "source_type": str(record.get("source_type") or ""),
            "source_reference": str(
                record.get("source_reference") or ""
            ),
            "confidence": float(
                record.get("confidence") or 0
            ),
            "raw_text": str(record.get("raw_text") or "")
        }

        documents.append(text)
        embeddings.append(embedding)
        ids.append(evidence_id)
        metadatas.append(metadata)

    if not ids:
        return {
            "indexed": 0,
            "message": "No searchable evidence found."
        }

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "indexed": len(ids),
        "total_stored": collection.count(),
        "message": "Evidence indexed successfully."
    }


# --------------------------------------------------
# HYBRID RETRIEVAL
# --------------------------------------------------

def search_evidence(
    question,
    year=None,
    facility=None,
    top_k=5
):
    """
    Retrieve ESG evidence using semantic and keyword search.
    """

    if not question.strip():
        raise ValueError("Search question cannot be empty.")

    total = collection.count()

    if total == 0:
        return {
            "status": "not_found",
            "question": question,
            "results": []
        }

    # Fetch stored evidence
    stored = collection.get(
        include=["documents", "metadatas", "embeddings"]
    )

    documents = stored["documents"]
    metadatas = stored["metadatas"]
    embeddings = stored["embeddings"]

    # Apply metadata filters
    filtered = []

    for index, metadata in enumerate(metadatas):

        if year is not None:
            if metadata.get("year") != str(year):
                continue

        if facility:
            if metadata.get("facility", "").lower() != facility.lower():
                continue

        filtered.append(index)

    if not filtered:
        return {
            "status": "not_found",
            "question": question,
            "filters_applied": {
                "year": year,
                "facility": facility
            },
            "results": []
        }

    # Semantic similarity
    model = get_embedding_model()

    query_embedding = model.encode(
        question
    ).reshape(1, -1)

    semantic_scores = cosine_similarity(
        query_embedding,
        embeddings
    )[0]

    # Keyword similarity
    corpus = [
        documents[index]
        for index in filtered
    ]

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2)
    )

    keyword_matrix = vectorizer.fit_transform(
        corpus + [question]
    )

    keyword_scores = cosine_similarity(
        keyword_matrix[-1],
        keyword_matrix[:-1]
    )[0]

    # Combine semantic and keyword scores
    ranked_results = []

    for position, original_index in enumerate(filtered):

        semantic_score = float(
            semantic_scores[original_index]
        )

        keyword_score = float(
            keyword_scores[position]
        )

        hybrid_score = (
            0.65 * semantic_score
            + 0.35 * keyword_score
        )

        metadata = metadatas[original_index]

        ranked_results.append({
            "metric": metadata.get("metric"),
            "value": metadata.get("value"),
            "unit": metadata.get("unit"),
            "year": metadata.get("year"),
            "facility": metadata.get("facility"),
            "source_type": metadata.get("source_type"),
            "source_reference": metadata.get(
                "source_reference"
            ),
            "raw_text": metadata.get("raw_text"),
            "confidence": metadata.get("confidence"),
            "semantic_score": round(semantic_score, 4),
            "keyword_score": round(keyword_score, 4),
            "hybrid_score": round(hybrid_score, 4)
        })

    ranked_results.sort(
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

    results = ranked_results[:top_k]

    return {
        "status": "found" if results else "not_found",
        "question": question,
        "filters_applied": {
            "year": year,
            "facility": facility
        },
        "retrieval_method": "hybrid_semantic_keyword",
        "total_candidates": len(filtered),
        "results": results
    }
