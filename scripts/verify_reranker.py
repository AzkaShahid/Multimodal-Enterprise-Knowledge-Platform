
from app.retrieval.hybrid_search import (
    hybrid_search
)

from app.retrieval.reranker import (
    rerank_results
)


def main():

    query = (
        "Who must approve an expense "
        "of more than $5000?"
    )

    candidates = hybrid_search(
        query,
        top_k=8
    )

    print("\n=== BEFORE RERANKING ===")

    for result in candidates:

        print(
            result["rank"],
            result["filename"],
            round(result["rrf_score"], 5)
        )

    results = rerank_results(
        query,
        candidates,
        top_k=5
    )

    print("\n=== AFTER RERANKING ===")

    for result in results:

        print(
            f"Rank: {result['rank']} | "
            f"Previous: {result['previous_rank']} | "
            f"Source: {result['filename']} | "
            f"Score: {result['rerank_score']:.4f}"
        )


if __name__ == "__main__":
    main()
