
import json

from app.ml.classifier import (
    classify_text,
    assign_cluster,
)


samples = [
    {
        "expected": "HR",
        "text": (
            "Employees must submit annual leave "
            "requests to their reporting manager."
        ),
    },
    {
        "expected": "Finance",
        "text": (
            "The finance manager approved the invoice "
            "payment and expense reimbursement."
        ),
    },
    {
        "expected": "IT",
        "text": (
            "Production servers require database "
            "backups and network security updates."
        ),
    },
    {
        "expected": "Legal",
        "text": (
            "All vendors must sign non-disclosure "
            "agreements before contract approval."
        ),
    },
    {
        "expected": "Operations",
        "text": (
            "Warehouse inventory levels must be "
            "monitored for stock replenishment."
        ),
    },
    {
        "expected": "Sales",
        "text": (
            "The marketing campaign increased customer "
            "acquisition and lead conversion."
        ),
    },
    {
        "expected": "Unknown",
        "text": (
            "The weather is pleasant today. "
            "I am going for a walk."
        ),
    },
    {
        "expected": "Unknown",
        "text": "",
    },
]


def main():
    correct = 0

    for sample in samples:
        result = classify_text(sample["text"])

        result["cluster_id"] = assign_cluster(
            sample["text"]
        )

        passed = (
            result["department"]
            == sample["expected"]
        )

        correct += int(passed)

        print("\n" + "=" * 50)
        print("Text:", sample["text"])
        print("Expected:", sample["expected"])
        print("Match:", passed)

        print(json.dumps(result, indent=2))

    print("\n=== INFERENCE VERIFICATION ===")
    print(f"Matched expectations: {correct}/{len(samples)}")


if __name__ == "__main__":
    main()
