
import json
from pathlib import Path

from app.embeddings.encoder import (
    embed_texts,
    MODEL_NAME,
    EMBEDDING_DIMENSION,
)

from app.vectorstore.qdrant_store import (
    QdrantStore,
)


CHUNKS_PATH = Path(
    "data/processed/chunks.json"
)

REPORT_PATH = Path(
    "reports/retrieval/indexing_summary.json"
)


def main():
    chunks = json.loads(
        CHUNKS_PATH.read_text(
            encoding="utf-8"
        )
    )

    chunks = [
        chunk
        for chunk in chunks
        if chunk["text"].strip()
    ]

    if not chunks:
        raise ValueError(
            "No indexable document chunks found"
        )

    chunk_ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError(
            "Duplicate chunk IDs detected"
        )

    print("=== KNOWLEDGE BASE INDEXING ===")

    print("Embedding model:", MODEL_NAME)

    print("Total chunks:", len(chunks))

    embeddings = embed_texts([
        chunk["text"]
        for chunk in chunks
    ])

    print("Embedding shape:", embeddings.shape)

    with QdrantStore() as store:
        before = store.count()

        indexed = store.upsert_chunks(
            chunks,
            embeddings,
        )

        removed = store.synchronize(
            chunk_ids
        )

        after = store.count()

    summary = {
        "embedding_model": MODEL_NAME,
        "embedding_dimension": EMBEDDING_DIMENSION,
        "input_chunks": len(chunks),
        "points_before": before,
        "upserted_points": indexed,
        "stale_points_removed": removed,
        "total_indexed_points": after,
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_PATH.write_text(
        json.dumps(summary, indent=2),
        encoding="utf-8",
    )

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
