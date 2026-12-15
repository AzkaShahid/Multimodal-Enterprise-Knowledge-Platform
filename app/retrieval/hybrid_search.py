
from app.retrieval.semantic_search import (
    semantic_search,
    build_citation
)

from app.retrieval.bm25_search import bm25_search

from app.retrieval.fusion import (
    reciprocal_rank_fusion
)


def hybrid_search(
    query,
    top_k=5,
    candidate_k=12,
    department=None,
    filename=None,
    include_vision=False,
    store=None
):

    query = query.strip()

    if not query:
        raise ValueError("Query cannot be empty")

    if not 1 <= top_k <= candidate_k <= 100:
        raise ValueError("Invalid retrieval limits")

    dense_results = semantic_search(
        query=query,
        top_k=candidate_k,
        department=department,
        filename=filename,
        include_vision=include_vision,
        store=store
    )

    keyword_results = bm25_search(
        query=query,
        top_k=candidate_k,
        department=department,
        filename=filename,
        include_vision=include_vision
    )

    results = reciprocal_rank_fusion(
        rankings={
            "dense": dense_results,
            "bm25": keyword_results
        },
        top_k=top_k
    )

    return [
        {
            **result,
            "citation": build_citation(result),
            "retrieval_method": "hybrid"
        }
        for result in results
    ]
