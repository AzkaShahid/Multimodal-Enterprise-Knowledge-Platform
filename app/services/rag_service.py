
from time import perf_counter

from app.retrieval.secure_search import secure_retrieve
from app.rag.context_builder import build_context
from app.rag.generator import generate_answer
from app.services.permissions import (
    get_allowed_document_ids,
)


def answer_authorized_question(
    db,
    user,
    store,
    question,
    mode="hybrid",
    top_k=8,
):
    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty")

    start = perf_counter()

    allowed_ids = get_allowed_document_ids(
        db, user
    )

    results = secure_retrieve(
        query=question,
        store=store,
        allowed_document_ids=allowed_ids,
        mode=mode,
        top_k=top_k,
    )

    # Fail closed before building LLM context.
    if any(
        item["document_id"] not in allowed_ids
        for item in results
    ):
        raise RuntimeError(
            "Unauthorized retrieval detected"
        )

    context = build_context(
    results,
    max_chars=8000,
    max_chunks=top_k,
)

    retrieval_seconds = perf_counter() - start

    generation_start = perf_counter()

    response = generate_answer(
        question,
        context["context"],
        context["sources"],
    )

    generation_seconds = (
        perf_counter() - generation_start
    )

    cited_ids = set(response["citations"])

    sources = [
        source for source in context["sources"]
        if source["citation_id"] in cited_ids
    ]

    return {
        "query": question,
        **response,
        "sources": sources,
        "retrieval_mode": mode,
        "context_chunks": context["source_count"],
        "timing": {
            "retrieval_seconds": round(
                retrieval_seconds, 3
            ),
            "generation_seconds": round(
                generation_seconds, 3
            ),
            "total_seconds": round(
                perf_counter() - start, 3
            ),
        },
        "context_document_ids": sorted({
    source["document_id"]
    for source in context["sources"]
}),
        
    }
