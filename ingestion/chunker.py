
import hashlib


def chunk_text(
    text,
    chunk_size=180,
    overlap=30,
):
    if chunk_size <= 0:
        raise ValueError("Chunk size must be positive")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "Overlap must be smaller than chunk size"
        )

    words = text.split()

    if not words:
        return []

    chunks = []
    start = 0

    while start < len(words):
        end = min(
            start + chunk_size,
            len(words)
        )

        chunks.append({
            "text": " ".join(words[start:end]),
            "start_word": start,
            "end_word": end,
            "word_count": end - start,
        })

        if end == len(words):
            break

        start = end - overlap

    return chunks


def chunk_document(document, chunk_size=180, overlap=30):
    results = []

    classification = document.get("classification", {})

    for section_index, section in enumerate(document["sections"]):

        text = section.get("clean_text", "")

        chunks = chunk_text(
            text,
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for chunk_index, chunk in enumerate(chunks):

            chunk_key = (
                f"{document['document_id']}:"
                f"{section_index}:"
                f"{chunk['start_word']}:"
                f"{chunk['end_word']}"
            )

            chunk_id = hashlib.sha256(
                chunk_key.encode("utf-8")
            ).hexdigest()[:24]

            results.append({
                "chunk_id": chunk_id,
                "document_id": document["document_id"],
                "filename": document["filename"],
                "file_type": document["file_type"],
                "page": section.get("page"),
                "row": section.get("row"),
                "section_index": section_index,
                "chunk_index": chunk_index,

                # Day 2: ML classification metadata
                "department": classification.get(
                    "department", "Unknown"
                ),
                "classification_confidence": classification.get(
                    "confidence", 0.0
                ),
                "cluster_id": classification.get(
                    "cluster_id"
                ),
                "classification_review_required": classification.get(
                    "requires_review", True
                ),

                **chunk,
                
                "extraction_method": section.get(
    "extraction_method",
    "NATIVE",
),

"ocr_confidence": section.get(
    "ocr_confidence"
),

"ocr_review_required": section.get(
    "ocr_review_required",
    False,
),

"content_type": "source_text",
            })
            
            
    for section_index, section in enumerate(
        document["sections"]
    ):
        vision = section.get("vision", {})

        if vision.get("status") != "COMPLETED":
            continue

        description = vision.get(
            "description",
            "",
        ).strip()

        if not description:
            continue

        for chunk_index, chunk in enumerate(
            chunk_text(
                description,
                chunk_size,
                overlap,
            )
        ):
            identifier = (
                f"{document['document_id']}:"
                f"vision:{section_index}:"
                f"{chunk_index}"
            )

            chunk_id = hashlib.sha256(
                identifier.encode("utf-8")
            ).hexdigest()[:24]

            results.append({
                "chunk_id": chunk_id,
                "document_id": document["document_id"],
                "filename": document["filename"],
                "file_type": document["file_type"],
                "page": section.get("page"),
                "row": section.get("row"),
                "section_index": section_index,
                "chunk_index": chunk_index,
                "department": classification.get(
                    "department",
                    "Unknown",
                ),
                "classification_confidence": (
                    classification.get(
                        "confidence",
                        0.0,
                    )
                ),
                "classification_review_required": (
                    classification.get(
                        "requires_review",
                        True,
                    )
                ),
                "cluster_id": classification.get(
                    "cluster_id"
                ),
                "content_type": "vision_description",
                "extraction_method": "VISION",
                "vision_model": vision.get("model"),
                "ocr_confidence": None,
                "ocr_review_required": True,
                **chunk,
            })


    return results