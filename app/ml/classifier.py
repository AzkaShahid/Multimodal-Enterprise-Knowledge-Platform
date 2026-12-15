
from pathlib import Path
from functools import lru_cache

import joblib


CLASSIFIER_PATH = Path(
    "models/document_classifier.joblib"
)

CLUSTERER_PATH = Path(
    "models/document_clusterer.joblib"
)

CONFIDENCE_THRESHOLD = 0.55


@lru_cache(maxsize=1)
def load_classifier():
    if not CLASSIFIER_PATH.exists():
        raise FileNotFoundError(
            "Classifier not found. Train the model first."
        )

    return joblib.load(CLASSIFIER_PATH)


@lru_cache(maxsize=1)
def load_clusterer():
    if not CLUSTERER_PATH.exists():
        raise FileNotFoundError(
            "Clusterer not found. Train clusters first."
        )

    return joblib.load(CLUSTERER_PATH)


def classify_text(
    text,
    threshold=CONFIDENCE_THRESHOLD,
):
    if not 0 <= threshold <= 1:
        raise ValueError(
            "Threshold must be between 0 and 1"
        )

    if not text or not text.strip():
        return {
            "department": "Unknown",
            "predicted_department": None,
            "confidence": 0.0,
            "requires_review": True,
            "reason": "EMPTY_TEXT",
            "alternatives": [],
        }

    artifact = load_classifier()

    model = artifact["model"]

    probabilities = model.predict_proba(
        [text]
    )[0]

    ranked_indices = probabilities.argsort()[::-1]

    best_index = ranked_indices[0]

    prediction = str(
        model.classes_[best_index]
    )

    confidence = float(
        probabilities[best_index]
    )

    requires_review = confidence < threshold

    alternatives = [
        {
            "department": str(model.classes_[index]),
            "confidence": round(
                float(probabilities[index]),
                4,
            ),
        }
        for index in ranked_indices[:3]
    ]

    return {
        "department": (
            "Unknown"
            if requires_review
            else prediction
        ),
        "predicted_department": prediction,
        "confidence": round(confidence, 4),
        "requires_review": requires_review,
        "reason": (
            "LOW_CONFIDENCE"
            if requires_review
            else None
        ),
        "alternatives": alternatives,
        "model_name": artifact["model_name"],
        "model_version": artifact["model_version"],
    }


def assign_cluster(text):
    if not text or not text.strip():
        return None

    artifact = load_clusterer()

    vectorizer = artifact["vectorizer"]
    model = artifact["model"]

    features = vectorizer.transform([text])

    if features.nnz == 0:
        return None

    cluster_id = model.predict(features)[0]

    return int(cluster_id)


def classify_document(document):
    text = "\n".join(
        section.get(
            "clean_text",
            section.get("text", ""),
        )
        for section in document["sections"]
    )

    classification = classify_text(text)

    classification["cluster_id"] = assign_cluster(
        text
    )

    # Do not silently accept classification
    # when document extraction is incomplete.
    if document["status"] == "OCR_PENDING":
        classification["requires_review"] = True
        classification["department"] = "Unknown"
        classification["reason"] = "OCR_PENDING"

    document["classification"] = classification

    return document
