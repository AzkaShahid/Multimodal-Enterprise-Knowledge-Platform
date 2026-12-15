import json
from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

from app.ml.classifier import classify_text


CASES = [
    ("HR", "New employees must complete onboarding and probation reviews."),
    ("HR", "Staff annual leave requests require supervisor approval."),
    ("HR", "Employee performance appraisals are conducted twice yearly."),

    ("Finance", "Domestic business travel expenses are reimbursed up to $250 per day."),
    ("Finance", "Accounts payable must reconcile supplier invoices against purchase orders."),
    ("Finance", "Quarterly expenditure forecasts require budget controller approval."),

    ("IT", "Database replication failures must trigger infrastructure alerts."),
    ("IT", "Production API credentials must be rotated every ninety days."),
    ("IT", "Endpoint devices require security patches and malware protection."),

    ("Legal", "Third-party agreements must comply with contractual obligations."),
    ("Legal", "Personal data processing requires appropriate legal authorization."),
    ("Legal", "Supplier confidentiality agreements require legal counsel review."),

    ("Operations", "Visitors must register at reception before entering restricted facilities."),
    ("Operations", "Warehouse stock shortages require replenishment orders."),
    ("Operations", "Equipment maintenance inspections must be scheduled monthly."),

    ("Sales", "Prospective customers must receive product quotations within one business day."),
    ("Sales", "Account executives monitor conversion rates and sales pipeline targets."),
    ("Sales", "Customer acquisition campaigns must track qualified leads."),
]

LABELS = [
    "HR",
    "Finance",
    "IT",
    "Legal",
    "Operations",
    "Sales",
    "Unknown",
]


def main():
    actual = []
    predicted = []
    results = []

    for department, text in CASES:
        result = classify_text(text)

        prediction = result["department"]

        actual.append(department)
        predicted.append(prediction)

        results.append({
            "text": text,
            "actual": department,
            "predicted": prediction,
            "confidence": result["confidence"],
            "requires_review": result["requires_review"],
            "correct": department == prediction,
        })

    errors = [
        item for item in results
        if not item["correct"]
    ]

    high_confidence_errors = [
        item for item in errors
        if item["confidence"] >= 0.75
    ]

    summary = {
        "total_examples": len(CASES),
        "accuracy": accuracy_score(actual, predicted),
        "macro_f1": f1_score(
            actual,
            predicted,
            labels=LABELS[:6],
            average="macro",
            zero_division=0,
        ),
        "review_count": sum(
            item["requires_review"]
            for item in results
        ),
        "high_confidence_errors": len(
            high_confidence_errors
        ),
        "classification_report": classification_report(
            actual,
            predicted,
            labels=LABELS,
            output_dict=True,
            zero_division=0,
        ),
        "confusion_matrix": confusion_matrix(
            actual,
            predicted,
            labels=LABELS,
        ).tolist(),
        "labels": LABELS,
    }

    output = {
        "summary": summary,
        "errors": errors,
        "results": results,
    }

    path = Path("reports/ml/challenge_evaluation.json")
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(summary, indent=2))

    print("\n=== MISCLASSIFICATIONS ===")

    for item in errors:
        print(
            item["actual"],
            "->",
            item["predicted"],
            "| Confidence:",
            round(item["confidence"], 3),
        )


if __name__ == "__main__":
    main()