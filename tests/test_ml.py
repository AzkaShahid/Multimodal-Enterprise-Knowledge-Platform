

from pathlib import Path

import pandas as pd
import pytest

from app.ml.dataset import (
    load_dataset,
    split_dataset,
    verify_no_leakage,
)

from app.ml.trainer import (
    get_models,
    calculate_metrics,
)

from app.ml.classifier import (
    classify_text,
    classify_document,
    assign_cluster,
    load_classifier,
    load_clusterer,
)

from ingestion.chunker import chunk_document


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def splits(dataset):
    return split_dataset(dataset)


def test_dataset_size(dataset):
    assert len(dataset) == 600


def test_department_count(dataset):
    assert dataset["department"].nunique() == 6


def test_balanced_dataset(dataset):
    counts = dataset["department"].value_counts()

    assert all(counts == 100)


def test_unique_document_ids(dataset):
    assert dataset["document_id"].is_unique


def test_no_duplicate_text(dataset):
    assert dataset["text"].is_unique


def test_topic_group_count(dataset):
    assert dataset["topic_group"].nunique() == 60


def test_split_sizes(splits):
    train, validation, test = splits

    assert len(train) == 360
    assert len(validation) == 120
    assert len(test) == 120


def test_no_topic_leakage(splits):
    assert verify_no_leakage(*splits)


def test_no_document_overlap(splits):
    train, validation, test = splits

    a = set(train["document_id"])
    b = set(validation["document_id"])
    c = set(test["document_id"])

    assert not a & b
    assert not a & c
    assert not b & c


def test_all_departments_in_splits(splits):
    for split in splits:
        assert split["department"].nunique() == 6


def test_balanced_split(splits):
    train, validation, test = splits

    assert all(
        train["department"].value_counts() == 60
    )

    assert all(
        validation["department"].value_counts() == 20
    )

    assert all(
        test["department"].value_counts() == 20
    )


def test_reproducible_split(dataset):
    first = split_dataset(dataset)
    second = split_dataset(dataset)

    for a, b in zip(first, second):
        pd.testing.assert_frame_equal(a, b)


def test_three_models_available():
    assert len(get_models()) == 3


def test_tfidf_pipeline():
    for model in get_models().values():
        assert "tfidf" in model.named_steps
        assert "classifier" in model.named_steps


def test_metric_calculation():
    actual = ["HR", "IT", "Finance"]
    predicted = ["HR", "IT", "Finance"]

    metrics = calculate_metrics(
        actual,
        predicted,
    )

    assert metrics["accuracy"] == 1.0
    assert metrics["f1_score"] == 1.0


def test_classifier_artifact_exists():
    assert Path(
        "models/document_classifier.joblib"
    ).exists()


def test_clusterer_artifact_exists():
    assert Path(
        "models/document_clusterer.joblib"
    ).exists()


def test_classifier_classes():
    artifact = load_classifier()

    assert len(artifact["classes"]) == 6


def test_classifier_empty_text():
    result = classify_text("")

    assert result["department"] == "Unknown"
    assert result["requires_review"] is True
    assert result["confidence"] == 0.0


def test_classifier_whitespace():
    result = classify_text("   ")

    assert result["reason"] == "EMPTY_TEXT"


def test_confidence_range():
    result = classify_text(
        "Database security and network configuration"
    )

    assert 0 <= result["confidence"] <= 1


def test_prediction_alternatives():
    result = classify_text(
        "Employee leave policy"
    )

    assert len(result["alternatives"]) == 3


def test_low_confidence_review():
    result = classify_text(
        "Annual financial report",
        threshold=1.0,
    )

    assert result["requires_review"] is True


def test_invalid_threshold():
    with pytest.raises(ValueError):
        classify_text(
            "Employee handbook",
            threshold=1.5,
        )


def test_cluster_assignment():
    result = assign_cluster(
        "Invoice payment and reconciliation"
    )

    artifact = load_clusterer()

    assert isinstance(result, int)
    assert 0 <= result < artifact["model"].n_clusters


def test_empty_cluster_assignment():
    assert assign_cluster("") is None


def test_document_classification():
    document = {
        "status": "EXTRACTED",
        "sections": [
            {
                "clean_text": (
                    "Network security and firewall configuration"
                )
            }
        ],
    }

    result = classify_document(document)

    assert "classification" in result
    assert "confidence" in result["classification"]


def test_ocr_pending_classification():
    document = {
        "status": "OCR_PENDING",
        "sections": [
            {"clean_text": ""}
        ],
    }

    result = classify_document(document)

    classification = result["classification"]

    assert classification["department"] == "Unknown"
    assert classification["requires_review"] is True
    assert classification["reason"] == "OCR_PENDING"


def test_chunk_classification_metadata():
    document = {
        "document_id": "test-doc",
        "filename": "policy.txt",
        "file_type": "txt",
        "sections": [
            {
                "clean_text": "Employee leave policy",
                "page": None,
            }
        ],
        "classification": {
            "department": "HR",
            "confidence": 0.85,
            "cluster_id": 2,
            "requires_review": False,
        },
    }

    chunks = chunk_document(document)

    assert chunks[0]["department"] == "HR"
    assert chunks[0]["classification_confidence"] == 0.85
    assert chunks[0]["cluster_id"] == 2


def test_missing_classification_metadata():
    document = {
        "document_id": "test-doc",
        "filename": "policy.txt",
        "file_type": "txt",
        "sections": [
            {
                "clean_text": "Company policy"
            }
        ],
    }

    chunks = chunk_document(document)

    assert chunks[0]["department"] == "Unknown"
    assert chunks[0]["classification_review_required"]
