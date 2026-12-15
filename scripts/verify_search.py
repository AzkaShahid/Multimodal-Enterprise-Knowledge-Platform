
import json
from pathlib import Path

from app.retrieval.semantic_search import (
    semantic_search,
)

from app.vectorstore.qdrant_store import (
    QdrantStore,
)


QUERIES = [
    {
        "query": "How many vacation days do employees receive?",
        "expected": "employee_handbook.pdf",
    },
    {
        "query": "Who approves expenses above five thousand dollars?",
        "expected": "finance_policy.pdf",
    },
    {
        "query": "How often are database backups performed?",
        "expected": "it_security_policy.docx",
    },
    {
        "query": "How long must company legal records be retained?",
        "expected": "legal_compliance.docx",
    },
    {
        "query": "Which products have insufficient warehouse stock?",
        "expected": "inventory_report.csv",
    },
    {
        "query": "What is the quarterly revenue target?",
        "expected": "sales_strategy.txt",
    },
    {
        "query": "Who approved purchase order PO-2026-104?",
        "expected": "purchase_approval.png",
    },
    {
        "query": "When do temporary visitor passes expire?",
        "expected": "scanned_facility_policy.pdf",
    },
]


def main():
    evaluations = []

    top1_hits = 0
    top3_hits = 0

    reciprocal_ranks = []

    with QdrantStore() as store:
        for sample in QUERIES:
            results = semantic_search(
                sample["query"],
                top_k=3,
                store=store,
            )

            filenames = [
                result["filename"]
                for result in results
            ]

            expected = sample["expected"]

            top1 = bool(
                filenames
                and filenames[0] == expected
            )

            top3 = expected in filenames

            rank = (
                filenames.index(expected) + 1
                if top3
                else None
            )

            reciprocal_rank = (
                1 / rank
                if rank
                else 0.0
            )

            top1_hits += int(top1)
            top3_hits += int(top3)

            reciprocal_ranks.append(
                reciprocal_rank
            )

            print("\n" + "=" * 60)

            print("Query:", sample["query"])

            print("Expected:", expected)

            for result in results:
                print(
                    f"\nRank {result['rank']} | "
                    f"Score: {result['score']:.4f}"
                )

                print(
                    "Source:",
                    result["citation"],
                )

                print(
                    "Text:",
                    result["text"][:300],
                )

            print("\nTop-1 hit:", top1)

            print("Top-3 hit:", top3)

            evaluations.append({
                "query": sample["query"],
                "expected_source": expected,
                "retrieved_sources": filenames,
                "top1_hit": top1,
                "top3_hit": top3,
                "reciprocal_rank": reciprocal_rank,
                "results": results,
            })

    total = len(QUERIES)

    summary = {
        "total_queries": total,
        "top1_hits": top1_hits,
        "top3_hits": top3_hits,
        "hit_rate_at_1": top1_hits / total,
        "hit_rate_at_3": top3_hits / total,
        "mrr_at_3": (
            sum(reciprocal_ranks) / total
        ),
        "evaluations": evaluations,
    }

    path = Path(
        "reports/retrieval/semantic_evaluation.json"
    )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print("\n=== RETRIEVAL EVALUATION ===")

    print(
        f"Top-1 hits: {top1_hits}/{total}"
    )

    print(
        f"Top-3 hits: {top3_hits}/{total}"
    )

    print(
        f"MRR@3: {summary['mrr_at_3']:.4f}"
    )


if __name__ == "__main__":
    main()
