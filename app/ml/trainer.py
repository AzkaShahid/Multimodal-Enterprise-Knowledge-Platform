
from pathlib import Path
import json

import joblib
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer

from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.naive_bayes import MultinomialNB

from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import StratifiedGroupKFold

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    ConfusionMatrixDisplay,
)


MODEL_DIR = Path("models")
REPORT_DIR = Path("reports/ml")

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def create_pipeline(classifier):
    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                stop_words="english",
                ngram_range=(1, 2),
                max_features=10000,
                sublinear_tf=True,
            ),
        ),
        ("classifier", classifier),
    ])


def get_models():
    return {
        "logistic_regression": create_pipeline(
            LogisticRegression(
                max_iter=2000,
                C=2.0,
                random_state=42,
            )
        ),

        "linear_svm": create_pipeline(
            LinearSVC(
                C=1.0,
                random_state=42,
            )
        ),

        "naive_bayes": create_pipeline(
            MultinomialNB(alpha=0.5)
        ),
    }


def calculate_metrics(y_true, y_pred):
    return {
        "accuracy": float(
            accuracy_score(y_true, y_pred)
        ),
        "precision": float(
            precision_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
        "recall": float(
            recall_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
        "f1_score": float(
            f1_score(
                y_true,
                y_pred,
                average="macro",
                zero_division=0,
            )
        ),
    }


def save_confusion_matrix(
    y_true,
    y_pred,
    filename,
    title,
):
    labels = sorted(set(y_true) | set(y_pred))

    fig, ax = plt.subplots(figsize=(8, 6))

    ConfusionMatrixDisplay.from_predictions(
        y_true,
        y_pred,
        labels=labels,
        cmap="Blues",
        ax=ax,
        colorbar=False,
    )

    ax.set_title(title)

    fig.tight_layout()
    fig.savefig(
        REPORT_DIR / filename,
        dpi=150,
    )

    plt.close(fig)


def train_and_evaluate(train, validation, test):
    x_train = train["text"]
    y_train = train["department"]

    x_validation = validation["text"]
    y_validation = validation["department"]

    models = get_models()

    results = []

    for name, model in models.items():
        print(f"\nTraining: {name}")

        model.fit(x_train, y_train)

        predictions = model.predict(x_validation)

        metrics = calculate_metrics(
            y_validation,
            predictions,
        )

        results.append({
            "model": name,
            **metrics,
        })

        save_confusion_matrix(
            y_validation,
            predictions,
            f"{name}_validation_matrix.png",
            f"{name} - Validation",
        )

        print(json.dumps(metrics, indent=2))

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        ["f1_score", "accuracy"],
        ascending=False,
    )

    results_df.to_csv(
        REPORT_DIR / "model_comparison.csv",
        index=False,
    )

    best_name = results_df.iloc[0]["model"]

    print(f"\nSelected model: {best_name}")

    # Combine training and validation data
    # after model selection.
    development = pd.concat(
        [train, validation],
        ignore_index=True,
    )

    x_development = development["text"]
    y_development = development["department"]

    # Group-aware probability calibration.
    # The complete TF-IDF pipeline is calibrated
    # to avoid preprocessing leakage.
    group_cv = StratifiedGroupKFold(
        n_splits=4,
        shuffle=True,
        random_state=42,
    )

    calibration_splits = list(
        group_cv.split(
            x_development,
            y_development,
            groups=development["topic_group"],
        )
    )

    final_model = CalibratedClassifierCV(
        estimator=get_models()[best_name],
        method="sigmoid",
        cv=calibration_splits,
    )

    final_model.fit(
        x_development,
        y_development,
    )

    # The test set is used only now.
    test_predictions = final_model.predict(
        test["text"]
    )

    test_metrics = calculate_metrics(
        test["department"],
        test_predictions,
    )

    report = classification_report(
        test["department"],
        test_predictions,
        output_dict=True,
        zero_division=0,
    )

    save_confusion_matrix(
        test["department"],
        test_predictions,
        "best_model_test_matrix.png",
        f"{best_name} - Final Test",
    )

    artifact = {
        "model": final_model,
        "model_name": best_name,
        "classes": final_model.classes_.tolist(),
        "model_version": "1.0.0",
    }

    joblib.dump(
        artifact,
        MODEL_DIR / "document_classifier.joblib",
    )

    summary = {
        "selected_model": best_name,
        "training_documents": len(train),
        "validation_documents": len(validation),
        "test_documents": len(test),
        "final_training_documents": len(development),
        "test_metrics": test_metrics,
        "classification_report": report,
    }

    (REPORT_DIR / "training_summary.json").write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    test_results = test[
        ["document_id", "text", "department", "topic_group"]
    ].copy()

    test_results["predicted_department"] = (
        test_predictions
    )

    test_results["correct"] = (
        test_results["department"]
        == test_results["predicted_department"]
    )

    test_results.to_csv(
        REPORT_DIR / "test_predictions.csv",
        index=False,
    )

    print("\n=== MODEL COMPARISON ===")
    print(results_df.to_string(index=False))

    print("\n=== FINAL TEST METRICS ===")
    print(json.dumps(test_metrics, indent=2))

    print("\n=== CLASSIFICATION REPORT ===")
    print(
        classification_report(
            test["department"],
            test_predictions,
            zero_division=0,
        )
    )

    return summary
