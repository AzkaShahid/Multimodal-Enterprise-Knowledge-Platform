
import json

from pathlib import Path
from time import perf_counter
from statistics import mean

from app.evaluation.benchmark import BENCHMARK

from app.evaluation.metrics import (
    retrieval_metrics
)

from app.retrieval.semantic_search import (
    semantic_search
)

from app.retrieval.hybrid_search import (
    hybrid_search
)

from app.retrieval.reranker import (
    rerank_results,
    load_reranker
)

from app.embeddings.encoder import (
    load_embedding_model
)

from app.retrieval.bm25_search import (
    get_bm25_index
)

from app.vectorstore.qdrant_store import (
    QdrantStore
)


REPORT_PATH = Path(
    "reports/rag/retrieval_comparison.json"
)


def retrieve(query, mode, store):

    if mode == "semantic":

        return semantic_search(
            query,
            top_k=8,
            store=store
        )

    if mode == "hybrid":

        return hybrid_search(
            query,
            top_k=8,
            candidate_k=12,
            store=store
        )

    candidates = hybrid_search(
        query,
        top_k=12,
        candidate_k=12,
        store=store
    )

    return rerank_results(
        query,
        candidates,
        top_k=8
    )


def main():

    cases = [
        case for case in BENCHMARK
        if case["answerable"]
    ]

    modes = [
        "semantic",
        "hybrid",
        "reranked"
    ]

    # Load models before timing retrieval.

    load_embedding_model()
    get_bm25_index()
    load_reranker()

    comparison = {}
    details = []

    with QdrantStore() as store:

        for mode in modes:

            records = []

            print(f"\n=== {mode.upper()} ===")

            for case in cases:

                started = perf_counter()

                results = retrieve(
                    case["question"],
                    mode,
                    store
                )

                elapsed = (
                    perf_counter() - started
                )

                m1 = retrieval_metrics(
                    results,
                    case["expected_sources"],
                    k=1
                )

                m3 = retrieval_metrics(
                    results,
                    case["expected_sources"],
                    k=3
                )

                m5 = retrieval_metrics(
                    results,
                    case["expected_sources"],
                    k=5
                )

                m8 = retrieval_metrics(
                    results,
                    case["expected_sources"],
                    k=8
                )

                record = {
                    "case_id": case["id"],
                    "mode": mode,
                    "question": case["question"],
                    "expected_sources": case[
                        "expected_sources"
                    ],
                    "retrieved_sources": [
                        result["filename"]
                        for result in results
                    ],
                    "hit_at_1": m1["hit"],
                    "hit_at_3": m3["hit"],
                    "mrr_at_3": m3[
                        "reciprocal_rank"
                    ],
                    "recall_at_3": m3["recall"],
                    "recall_at_5": m5["recall"],
                    "all_sources_at_5": m5[
                        "all_sources_found"
                    ],
                    "all_sources_at_8": m8[
                        "all_sources_found"
                    ],
                    "seconds": elapsed
                }

                records.append(record)
                details.append(record)

                print(
                    case["id"],
                    "Hit@1:", m1["hit"],
                    "Recall@3:",
                    round(m3["recall"], 3)
                )

            metric_names = [
                "hit_at_1",
                "hit_at_3",
                "mrr_at_3",
                "recall_at_3",
                "recall_at_5",
                "all_sources_at_5",
                "all_sources_at_8",
                "seconds"
            ]

            comparison[mode] = {
                "queries": len(records),
                **{
                    name: round(
                        mean(
                            record[name]
                            for record in records
                        ),
                        4
                    )
                    for name in metric_names
                }
            }

    report = {
        "comparison": comparison,
        "details": details
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    REPORT_PATH.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("\n=== RETRIEVAL COMPARISON ===")

    print(
        json.dumps(comparison, indent=2)
    )


if __name__ == "__main__":
    main()
