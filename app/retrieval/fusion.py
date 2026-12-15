
def reciprocal_rank_fusion(
    rankings,
    k=60,
    top_k=10
):

    if k <= 0:
        raise ValueError("k must be positive")

    if top_k <= 0:
        raise ValueError("top_k must be positive")

    fused = {}

    for method, results in rankings.items():

        seen = set()

        for rank, result in enumerate(
            results,
            start=1
        ):

            chunk_id = result["chunk_id"]

            if chunk_id in seen:
                continue

            seen.add(chunk_id)

            if chunk_id not in fused:

                fused[chunk_id] = {
                    **result,
                    "rrf_score": 0.0,
                    "retrieval_sources": {}
                }

            fused[chunk_id]["rrf_score"] += (
                1.0 / (k + rank)
            )

            fused[chunk_id]["retrieval_sources"][
                method
            ] = {
                "rank": rank,
                "score": result.get("score")
            }

    results = sorted(
        fused.values(),
        key=lambda item: (
            -item["rrf_score"],
            item["chunk_id"]
        )
    )

    return [
        {
            **result,
            "rank": rank,
            "score": result["rrf_score"]
        }
        for rank, result in enumerate(
            results[:top_k],
            start=1
        )
    ]
