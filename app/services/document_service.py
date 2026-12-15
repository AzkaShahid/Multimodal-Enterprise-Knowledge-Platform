
import hashlib
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import Document, new_id
from ingestion.loader import load_document
from ingestion.preprocessor import preprocess_document
from ingestion.chunker import chunk_document
from app.multimodal.processor import (
    process_multimodal_document,
)
from app.ml.classifier import classify_document
from app.embeddings.encoder import embed_texts
from app.services.audit_service import log_event


SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".csv",
    ".txt",
    ".png",
    ".jpg",
    ".jpeg",
}


class DuplicateDocumentError(Exception):
    pass


def create_document(
    db,
    store,
    owner,
    filename,
    content,
    upload_directory,
    visibility="PRIVATE",
    department=None,
):
    filename = Path(
        filename.replace("\\", "/")
    ).name

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file format")

    if not content:
        raise ValueError("Document is empty")

    content_hash = hashlib.sha256(content).hexdigest()

    existing = db.scalar(
        select(Document).where(
            Document.content_hash == content_hash
        )
    )

    if existing:
        raise DuplicateDocumentError(
            "Document cannot be uploaded"
        )

    document_id = new_id()

    directory = Path(upload_directory)
    directory.mkdir(parents=True, exist_ok=True)

    source_path = directory / (
        f"{document_id}{extension}"
    )

    document = Document(
        id=document_id,
        content_hash=content_hash,
        filename=filename,
        source_path=str(source_path),
        file_type=extension.lstrip("."),
        file_size=len(content),
        owner_id=owner.id,
        department=department or owner.department,
        visibility=visibility,
        status="PROCESSING",
    )

    db.add(document)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise DuplicateDocumentError(
            "Document cannot be uploaded"
        )

    try:
        source_path.write_bytes(content)

        extracted = load_document(source_path)

        # PostgreSQL document ID is the canonical ID.
        extracted["document_id"] = document.id
        extracted["filename"] = filename

        extracted = process_multimodal_document(
            extracted
        )

        extracted = preprocess_document(extracted)
        extracted = classify_document(extracted)

        classification = extracted.get(
            "classification", {}
        )

        document.predicted_department = (
            classification.get("predicted_department")
        )

        document.classification_confidence = (
            classification.get("confidence")
        )

        if extracted["status"] == "OCR_PENDING":
            raise ValueError(
                "Document requires extraction review"
            )

        chunks = chunk_document(
            extracted,
            chunk_size=120,
            overlap=25,
        )

        chunks = [
            chunk for chunk in chunks
            if chunk.get("text", "").strip()
        ]

        if not chunks:
            raise ValueError("No searchable content")

        embeddings = embed_texts(
            [chunk["text"] for chunk in chunks]
        )

        store.upsert_chunks(chunks, embeddings)

        document.chunk_count = len(chunks)
        document.status = "READY"

        log_event(
            db,
            "DOCUMENT_INDEXED",
            user_id=owner.id,
            resource_id=document.id,
            details={
                "chunk_count": len(chunks),
                "file_type": document.file_type,
            },
        )

        db.commit()

        return document

    except Exception:
        db.rollback()

        # FAILED documents are excluded from retrieval
        # even if vector cleanup encounters an error.
        document.status = "FAILED"
        document.error = "Document processing failed"

        log_event(
            db,
            "DOCUMENT_PROCESSING_FAILED",
            user_id=owner.id,
            resource_id=document.id,
        )

        db.commit()

        try:
            store.delete_document(document.id)
        except Exception:
            pass

        return document


def serialize_document(document):
    return {
        "id": document.id,
        "filename": document.filename,
        "file_type": document.file_type,
        "file_size": document.file_size,
        "department": document.department,
        "predicted_department": (
            document.predicted_department
        ),
        "classification_confidence": (
            document.classification_confidence
        ),
        "visibility": document.visibility,
        "status": document.status,
        "chunk_count": document.chunk_count,
        "created_at": document.created_at,
        "error": document.error,
    }
