
import json

from app.retrieval.semantic_search import (
    build_citation
)


def build_context(
    results,
    max_chars=12000,
    max_chunks=8
):

    if max_chars <= 0 or max_chunks <= 0:
        raise ValueError("Invalid context limits")

    sources = []
    blocks = []

    seen_ids = set()
    seen_texts = set()

    used_chars = 0

    for result in results:

        if len(sources) >= max_chunks:
            break

        chunk_id = result["chunk_id"]

        text = result.get("text", "").strip()

        if not text:
            continue

        normalized = " ".join(
            text.lower().split()
        )

        if (
            chunk_id in seen_ids
            or normalized in seen_texts
        ):
            continue

        citation_id = f"S{len(sources) + 1}"

        source = {
            "citation_id": citation_id,
            "chunk_id": chunk_id,
            "document_id": result.get("document_id"),
            "filename": result.get("filename"),
            "page": result.get("page"),
            "row": result.get("row"),
            "department": result.get("department"),
            "citation": build_citation(result),
            "extraction_method": result.get(
                "extraction_method", "NATIVE"
            ),
            "content_type": result.get(
                "content_type", "source_text"
            ),
            "ocr_confidence": result.get(
                "ocr_confidence"
            ),
            "ocr_review_required": result.get(
                "ocr_review_required", False
            ),
            "rerank_score": result.get(
                "rerank_score"
            ),
            "text": text
        }

        block = json.dumps({
            "citation_id": citation_id,
            "source": source["citation"],
            "content_type": source["content_type"],
            "extraction_method": source[
                "extraction_method"
            ],
            "review_required": source[
                "ocr_review_required"
            ],
            "content": text
        }, ensure_ascii=False)

        required_chars = len(block) + (
            2 if blocks else 0
        )

        if used_chars + required_chars > max_chars:
            continue

        blocks.append(block)
        sources.append(source)

        used_chars += required_chars

        seen_ids.add(chunk_id)
        seen_texts.add(normalized)

    return {
        "context": "\n\n".join(blocks),
        "sources": sources,
        "source_count": len(sources),
        "context_chars": used_chars
    }
