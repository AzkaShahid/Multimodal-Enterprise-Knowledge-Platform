
from app.embeddings.encoder import embed_text

from app.vectorstore.qdrant_store import (
    QdrantStore,
)


def build_citation(result):
    filename = result.get(
        "filename",
        "Unknown source",
    )

    if result.get("page") is not None:
        return (
            f"{filename}, "
            f"page {result['page']}"
        )

    if result.get("row") is not None:
        return (
            f"{filename}, "
            f"data row {result['row']}"
        )

    return filename


def semantic_search(
    query,
    top_k=5,
    department=None,
    filename=None,
    include_vision=False,
    score_threshold=None,
    store=None,
    allowed_document_ids=None,
):
    if not query or not query.strip():
        raise ValueError(
            "Search query cannot be empty"
        )

    if allowed_document_ids is not None:
        if not allowed_document_ids:
            return []

    vector = embed_text(query)

    search_options = {
        "query_vector": vector,
        "top_k": top_k,
        "department": department,
        "filename": filename,
        "include_vision": include_vision,
        "score_threshold": score_threshold,
        "allowed_document_ids": allowed_document_ids,
    }

    if store is not None:
        results = store.search(
            **search_options
        )

    else:
        with QdrantStore() as local_store:
            results = local_store.search(
                **search_options
            )

    return [
        {
            **result,
            "rank": index + 1,
            "citation": build_citation(result),
        }
        for index, result in enumerate(results)
    ]
