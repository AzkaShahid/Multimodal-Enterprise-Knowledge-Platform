
from app.retrieval.semantic_search import (
    semantic_search,
    build_citation,
)
from app.retrieval.bm25_search import BM25Search
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import rerank_results


def secure_retrieve(
    query,
    store,
    allowed_document_ids,
    mode="hybrid",
    top_k=8,
    candidate_k=12,
):
    if not query.strip():
        raise ValueError("Query cannot be empty")

    if mode not in {"semantic", "hybrid", "reranked"}:
        raise ValueError("Invalid retrieval mode")

    if not 1 <= top_k <= candidate_k <= 100:
        raise ValueError("Invalid retrieval limits")

    if not allowed_document_ids:
        return []

    dense = semantic_search(
        query,
        top_k=(
            top_k if mode == "semantic"
            else candidate_k
        ),
        store=store,
        allowed_document_ids=allowed_document_ids,
    )

    # Defense in depth.
    dense = [
        item for item in dense
        if item["document_id"] in allowed_document_ids
    ]

    if mode == "semantic":
        return dense

    authorized_chunks = store.get_document_chunks(
        allowed_document_ids
    )

    authorized_chunks = [
        chunk for chunk in authorized_chunks
        if (
            chunk["document_id"] in allowed_document_ids
            and chunk.get("content_type", "source_text")
            == "source_text"
        )
    ]

    lexical_index = BM25Search(authorized_chunks)

    lexical = lexical_index.search(
        query,
        top_k=candidate_k,
    )

    results = reciprocal_rank_fusion(
        {
            "dense": dense,
            "bm25": lexical,
        },
        top_k=(
            candidate_k if mode == "reranked"
            else top_k
        ),
    )

    results = [
        item for item in results
        if item["document_id"] in allowed_document_ids
    ]

    for item in results:
        item["citation"] = build_citation(item)

    if mode == "reranked":
        results = rerank_results(
            query,
            results,
            top_k=top_k,
        )

    return results
