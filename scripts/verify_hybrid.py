
from app.retrieval.hybrid_search import (
    hybrid_search
)

from app.vectorstore.qdrant_store import (
    QdrantStore
)


QUERIES = [
    "PO-2026-104",
    "How much paid vacation can employees take?",
    "Who authorizes expenses above $5000?",
    "FAC-2026-08",
    "How often are database backups performed?"
]


def main():

    with QdrantStore() as store:

        for query in QUERIES:

            print(f"\nQUERY: {query}")

            results = hybrid_search(
                query,
                top_k=3,
                store=store
            )

            for result in results:

                print(
                    f"Rank: {result['rank']} | "
                    f"Source: {result['citation']} | "
                    f"RRF: {result['rrf_score']:.6f}"
                )

                print(
                    "Retrieval sources:",
                    result["retrieval_sources"]
                )


if __name__ == "__main__":
    main()
