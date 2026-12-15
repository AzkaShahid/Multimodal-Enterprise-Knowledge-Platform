
from time import perf_counter

from app.retrieval.semantic_search import (
    semantic_search
)

from app.retrieval.hybrid_search import (
    hybrid_search
)

from app.retrieval.reranker import (
    rerank_results
)

from app.rag.context_builder import (
    build_context
)

from app.rag.generator import (
    generate_answer
)


def answer_question(
    query,
    retrieval_mode="reranked",
    top_k=8,
    candidate_k=12,
    department=None,
    filename=None,
    include_vision=False,
    store=None
):

    query = query.strip()

    if not query:
        raise ValueError("Question cannot be empty")

    if not 1 <= top_k <= candidate_k <= 100:
        raise ValueError("Invalid retrieval limits")

    started = perf_counter()

    options = {
        "department": department,
        "filename": filename,
        "include_vision": include_vision,
        "store": store
    }

    if retrieval_mode == "semantic":

        results = semantic_search(
            query,
            top_k=top_k,
            **options
        )

    elif retrieval_mode == "hybrid":

        results = hybrid_search(
            query,
            top_k=top_k,
            candidate_k=candidate_k,
            **options
        )

    elif retrieval_mode == "reranked":

        candidates = hybrid_search(
            query,
            top_k=candidate_k,
            candidate_k=candidate_k,
            **options
        )

        results = rerank_results(
            query,
            candidates,
            top_k=top_k
        )

    else:

        raise ValueError(
            "Unsupported retrieval mode"
        )

    retrieval_time = perf_counter() - started

    context_data = build_context(
        results,
        max_chunks=top_k
    )

    generation_started = perf_counter()

    response = generate_answer(
        query=query,
        context=context_data["context"],
        sources=context_data["sources"]
    )

    generation_time = (
        perf_counter() - generation_started
    )

    cited_ids = set(
        response.get("citations", [])
    )

    cited_sources = [
        source
        for source in context_data["sources"]
        if source["citation_id"] in cited_ids
    ]

    return {
        "query": query,
        **response,
        "retrieval_mode": retrieval_mode,
        "retrieved_chunks": len(results),
        "context_chunks": context_data[
            "source_count"
        ],
        "context_chars": context_data[
            "context_chars"
        ],
        "sources": cited_sources,
        "retrieved_sources": [
            {
                "filename": result.get("filename"),
                "chunk_id": result.get("chunk_id"),
                "rank": result.get("rank"),
                "rrf_score": result.get("rrf_score"),
                "rerank_score": result.get(
                    "rerank_score"
                )
            }
            for result in results
        ],
        "timing": {
            "retrieval_seconds": round(
                retrieval_time, 3
            ),
            "generation_seconds": round(
                generation_time, 3
            ),
            "total_seconds": round(
                perf_counter() - started, 3
            )
        }
    }
