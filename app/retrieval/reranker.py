
import os

from pathlib import Path
from functools import lru_cache


os.environ.setdefault(
    "HF_HOME",
    str(Path("models/huggingface").resolve())
)

from sentence_transformers import CrossEncoder


RERANKER_MODEL = (
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


@lru_cache(maxsize=1)
def load_reranker():

    return CrossEncoder(
        RERANKER_MODEL,
        max_length=512,
        device="cpu"
    )


def rerank_results(
    query,
    results,
    top_k=5
):

    if not query.strip():
        raise ValueError("Query cannot be empty")

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    if not results:
        return []

    model = load_reranker()

    pairs = [
        (query, result["text"])
        for result in results
    ]

    scores = model.predict(
        pairs,
        batch_size=8,
        show_progress_bar=False
    )

    reranked = []

    for result, score in zip(results, scores):

        reranked.append({
            **result,
            "previous_rank": result.get("rank"),
            "rerank_score": float(score),
            "reranker_model": RERANKER_MODEL
        })

    reranked.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return [
        {
            **result,
            "rank": rank
        }
        for rank, result in enumerate(
            reranked[:top_k],
            start=1
        )
    ]
