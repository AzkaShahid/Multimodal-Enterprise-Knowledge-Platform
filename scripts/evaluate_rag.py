
import argparse
import json

from pathlib import Path
from statistics import mean

from app.evaluation.benchmark import BENCHMARK

from app.evaluation.metrics import (
    evaluate_answer
)

from app.rag.pipeline import answer_question

from app.vectorstore.qdrant_store import (
    QdrantStore
)


REPORT_PATH = Path(
    "reports/rag/answer_evaluation.json"
)


QUICK_CASES = {
    "Q01",
    "Q03",
    "Q13",
    "Q15",
    "Q17",
    "Q19",
    "Q22",
    "Q23"
}


def average_metric(records, name):

    values = [
        record["metrics"][name]
        for record in records
        if record["metrics"][name] is not None
    ]

    return (
        round(mean(values), 4)
        if values
        else None
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--quick",
        action="store_true"
    )

    parser.add_argument(
        "--mode",
        choices=[
            "semantic",
            "hybrid",
            "reranked"
        ],
        default="reranked"
    )

    args = parser.parse_args()

    cases = [
        case for case in BENCHMARK
        if not args.quick
        or case["id"] in QUICK_CASES
    ]

    records = []
    errors = []

    with QdrantStore() as store:

        for case in cases:

            print(
                f"\n{case['id']}: "
                f"{case['question']}"
            )

            try:

                result = answer_question(
                    query=case["question"],
                    retrieval_mode=args.mode,
                    top_k=8,
                    store=store
                )

                metrics = evaluate_answer(
                    result,
                    case
                )

                records.append({
                    "case": case,
                    "result": result,
                    "metrics": metrics
                })

                print("Status:", result["status"])
                print("Answer:", result["answer"])
                print("Metrics:", metrics)

            except Exception as error:

                errors.append({
                    "case_id": case["id"],
                    "error": str(error)
                })

                print("ERROR:", error)

    summary = {
        "retrieval_mode": args.mode,
        "total_questions": len(cases),
        "completed_questions": len(records),
        "failed_executions": len(errors),
        "status_accuracy_completed": average_metric(
            records, "status_correct"
        ),
        "status_accuracy_all": round(
            sum(
                record["metrics"]["status_correct"]
                for record in records
            ) / len(cases),
            4
        ),
        "expected_term_coverage": average_metric(
            records, "term_coverage"
        ),
        "citation_source_recall": average_metric(
            records, "citation_source_recall"
        ),
        "correct_abstention_rate": average_metric(
            records, "correct_abstention"
        ),
        "average_response_seconds": (
            round(
                mean(
                    record["result"]["timing"][
                        "total_seconds"
                    ]
                    for record in records
                ),
                3
            )
            if records
            else None
        )
    }

    report = {
        "summary": summary,
        "records": records,
        "errors": errors
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    path = REPORT_PATH.with_name(
        f"answer_evaluation_{args.mode}"
        f"{'_quick' if args.quick else ''}.json"
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\n=== RAG EVALUATION SUMMARY ===")

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
