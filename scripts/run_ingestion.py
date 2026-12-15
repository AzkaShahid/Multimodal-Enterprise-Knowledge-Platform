
import json
from pathlib import Path

from ingestion.loader import (
    load_document,
    SUPPORTED_FORMATS,
)
from ingestion.preprocessor import (
    preprocess_document,
)
from ingestion.chunker import chunk_document
from app.ml.classifier import (
    classify_document,
    load_classifier,
    load_clusterer,
)
from app.multimodal.processor import (
    process_multimodal_document,
)

RAW = Path("data/raw")
OUTPUT = Path("data/processed")

OUTPUT.mkdir(parents=True, exist_ok=True)


def run_pipeline():
    documents = []
    all_chunks = []
    failures = []
    seen_ids = set()
    load_classifier()
    load_clusterer()


    for path in sorted(RAW.iterdir()):
        if not path.is_file():
            continue

        if path.suffix.lower() not in SUPPORTED_FORMATS:
            continue

        try:
            document = load_document(path)

            if document["document_id"] in seen_ids:
                print(f"Skipping duplicate: {path.name}")
                continue

            document = process_multimodal_document(document)

            document = preprocess_document(document)

            document = classify_document(document)

            chunks = chunk_document(document)

            documents.append(document)
            all_chunks.extend(chunks)

            seen_ids.add(document["document_id"])

            classification = document["classification"]

            print(
                f"{path.name} | "
                f"{document['status']} | "
                f"Department: {classification['department']} | "
                f"Confidence: {classification['confidence']:.2%} | "
                f"Cluster: {classification['cluster_id']} | "
                f"Chunks: {len(chunks)}"
            )

        except Exception as error:
            failures.append({
                "filename": path.name,
                "error": str(error),
            })

            print(f"FAILED: {path.name} - {error}")

    department_distribution = {}

    for document in documents:
        department = document[
            "classification"
        ]["department"]

        department_distribution[department] = (
            department_distribution.get(department, 0)
            + 1
        )

    summary = {
        "total_documents": len(documents),
        "extracted_documents": sum(
            doc["status"] == "EXTRACTED"
            for doc in documents
        ),
        "ocr_pending": sum(
            doc["status"] == "OCR_PENDING"
            for doc in documents
        ),
        "total_chunks": len(all_chunks),
        "total_words": sum(
            doc["total_words"]
            for doc in documents
        ),
        "failed_documents": len(failures),
        
        "classified_documents": sum(
    doc["classification"]["department"] != "Unknown"
    for doc in documents
),

"classification_review_required": sum(
    doc["classification"]["requires_review"]
    for doc in documents
),

"department_distribution": department_distribution,

"ocr_processed_documents": sum(
    doc["multimodal"]["ocr_sections"] > 0
    for doc in documents
),

"ocr_review_required": sum(
    doc["ocr_review_required"]
    for doc in documents
),

"vision_processed_documents": sum(
    doc["multimodal"]["vision_sections"] > 0
    for doc in documents
),

    }

    outputs = {
        "documents.json": documents,
        "chunks.json": all_chunks,
        "ingestion_summary.json": summary,
        "failures.json": failures,
    }

    for filename, data in outputs.items():
        (OUTPUT / filename).write_text(
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    print("\n=== INGESTION SUMMARY ===")
    print(json.dumps(summary, indent=2))

    return summary


if __name__ == "__main__":
    run_pipeline()
