
import base64
from io import BytesIO

import numpy as np
import pytest

from PIL import Image

from app.multimodal.ocr import (
    preprocess_image,
)

from app.multimodal.vision import (
    encode_image,
    analyze_image,
)

from app.multimodal import processor

from app.embeddings.encoder import (
    embed_text,
    embed_texts,
    cosine_similarity,
    EMBEDDING_DIMENSION,
)

from app.vectorstore.qdrant_store import (
    QdrantStore,
    generate_point_id,
)

from app.retrieval.semantic_search import (
    semantic_search,
    build_citation,
)


@pytest.fixture
def sample_image():
    return Image.new(
        "RGB",
        (400, 200),
        "white",
    )


@pytest.fixture
def sample_chunks():
    return [
        {
            "chunk_id": "chunk-1",
            "document_id": "doc-1",
            "filename": "hr.pdf",
            "department": "HR",
            "page": 1,
            "content_type": "source_text",
            "text": "Employees receive annual paid leave.",
        },
        {
            "chunk_id": "chunk-2",
            "document_id": "doc-2",
            "filename": "it.pdf",
            "department": "IT",
            "page": 2,
            "content_type": "source_text",
            "text": "Database backups occur every six hours.",
        },
    ]


@pytest.fixture(scope="module")
def sample_embeddings():
    return embed_texts([
        "Employees receive annual paid leave.",
        "Database backups occur every six hours.",
    ])


@pytest.fixture
def store(sample_chunks, sample_embeddings):
    with QdrantStore(
        path=":memory:"
    ) as database:
        database.upsert_chunks(
            sample_chunks,
            sample_embeddings,
        )

        yield database


def test_image_grayscale(sample_image):
    result = preprocess_image(sample_image)

    assert result.mode == "L"


def test_image_upscaling(sample_image):
    result = preprocess_image(sample_image)

    assert result.width == 1200


def test_image_aspect_ratio(sample_image):
    result = preprocess_image(sample_image)

    assert result.width / result.height == 2


def test_vision_image_encoding(sample_image):
    encoded = encode_image(sample_image)

    decoded = base64.b64decode(encoded)

    with Image.open(BytesIO(decoded)) as image:
        assert image.format == "JPEG"


def test_vision_disabled(
    sample_image,
    monkeypatch,
):
    monkeypatch.setenv(
        "NEXUS_VISION_ENABLED",
        "false",
    )

    result = analyze_image(sample_image)

    assert result["status"] == "DISABLED"


def test_native_document_preserved():
    document = {
        "file_type": "txt",
        "source_path": "example.txt",
        "sections": [
            {
                "text": "Company policy",
                "requires_ocr": False,
            }
        ],
    }

    result = processor.process_multimodal_document(
        document
    )

    assert result["status"] == "EXTRACTED"

    assert result["sections"][0]["text"] == (
        "Company policy"
    )


def test_native_extraction_method():
    document = {
        "file_type": "txt",
        "source_path": "example.txt",
        "sections": [
            {
                "text": "Policy",
                "requires_ocr": False,
            }
        ],
    }

    result = processor.process_multimodal_document(
        document
    )

    assert (
        result["sections"][0]["extraction_method"]
        == "NATIVE"
    )


def test_successful_ocr(
    tmp_path,
    sample_image,
    monkeypatch,
):
    path = tmp_path / "sample.png"

    sample_image.save(path)

    monkeypatch.setattr(
        processor,
        "extract_image_text",
        lambda image: {
            "text": "Purchase approved",
            "ocr_confidence": 0.95,
        },
    )

    monkeypatch.setenv(
        "NEXUS_VISION_ENABLED",
        "false",
    )

    document = {
        "file_type": "png",
        "source_path": str(path),
        "sections": [
            {
                "text": "",
                "requires_ocr": True,
            }
        ],
    }

    result = processor.process_multimodal_document(
        document
    )

    assert result["status"] == "EXTRACTED"

    assert (
        result["sections"][0]["text"]
        == "Purchase approved"
    )


def test_ocr_failure_remains_pending():
    document = {
        "file_type": "png",
        "source_path": "missing_image.png",
        "sections": [
            {
                "text": "",
                "requires_ocr": True,
            }
        ],
    }

    result = processor.process_multimodal_document(
        document
    )

    assert result["status"] == "OCR_PENDING"

    assert result["ocr_review_required"] is True


def test_low_ocr_confidence(
    tmp_path,
    sample_image,
    monkeypatch,
):
    path = tmp_path / "sample.png"

    sample_image.save(path)

    monkeypatch.setattr(
        processor,
        "extract_image_text",
        lambda image: {
            "text": "Unclear text",
            "ocr_confidence": 0.30,
        },
    )

    monkeypatch.setenv(
        "NEXUS_VISION_ENABLED",
        "false",
    )

    document = {
        "file_type": "png",
        "source_path": str(path),
        "sections": [
            {"requires_ocr": True}
        ],
    }

    result = processor.process_multimodal_document(
        document
    )

    assert result["ocr_review_required"] is True


def test_embedding_dimension(sample_embeddings):
    assert sample_embeddings.shape == (2, 384)


def test_embedding_dtype(sample_embeddings):
    assert sample_embeddings.dtype == np.float32


def test_embedding_normalization(sample_embeddings):
    norms = np.linalg.norm(
        sample_embeddings,
        axis=1,
    )

    assert np.allclose(norms, 1.0)


def test_single_embedding():
    vector = embed_text("Enterprise policy")

    assert vector.shape == (
        EMBEDDING_DIMENSION,
    )


def test_empty_embedding_batch():
    vectors = embed_texts([])

    assert vectors.shape == (0, 384)


def test_empty_text_rejected():
    with pytest.raises(ValueError):
        embed_text("   ")


def test_identical_vector_similarity(
    sample_embeddings,
):
    vector = sample_embeddings[0]

    score = cosine_similarity(
        vector,
        vector,
    )

    assert score == pytest.approx(1.0)


def test_zero_vector_rejected():
    with pytest.raises(ValueError):
        cosine_similarity(
            [0, 0],
            [1, 1],
        )


def test_semantic_similarity():
    vectors = embed_texts([
        "Employee vacation entitlement",
        "Annual paid leave for employees",
        "Network firewall configuration",
    ])

    related = cosine_similarity(
        vectors[0],
        vectors[1],
    )

    unrelated = cosine_similarity(
        vectors[0],
        vectors[2],
    )

    assert related > unrelated


def test_deterministic_point_id():
    assert (
        generate_point_id("chunk-1")
        == generate_point_id("chunk-1")
    )


def test_distinct_point_ids():
    assert (
        generate_point_id("chunk-1")
        != generate_point_id("chunk-2")
    )


def test_vector_database_count(store):
    assert store.count() == 2


def test_idempotent_upsert(
    store,
    sample_chunks,
    sample_embeddings,
):
    store.upsert_chunks(
        sample_chunks,
        sample_embeddings,
    )

    assert store.count() == 2


def test_vector_search(
    store,
    sample_embeddings,
):
    results = store.search(
        sample_embeddings[0],
        top_k=1,
    )

    assert results[0]["chunk_id"] == "chunk-1"


def test_department_filter(
    store,
    sample_embeddings,
):
    results = store.search(
        sample_embeddings[0],
        department="IT",
    )

    assert len(results) == 1

    assert results[0]["department"] == "IT"


def test_filename_filter(
    store,
    sample_embeddings,
):
    results = store.search(
        sample_embeddings[0],
        filename="hr.pdf",
    )

    assert len(results) == 1

    assert results[0]["filename"] == "hr.pdf"


def test_stale_point_removal(store):
    removed = store.synchronize([
        "chunk-1"
    ])

    assert removed == 1

    assert store.count() == 1


def test_page_citation():
    citation = build_citation({
        "filename": "policy.pdf",
        "page": 2,
    })

    assert citation == "policy.pdf, page 2"


def test_empty_query_rejected():
    with pytest.raises(ValueError):
        semantic_search("")


def test_semantic_search_integration(store):
    results = semantic_search(
        "Employees receive annual paid leave.",
        top_k=1,
        store=store,
    )

    assert results[0]["filename"] == "hr.pdf"

    assert results[0]["rank"] == 1

    assert results[0]["citation"] == (
        "hr.pdf, page 1"
    )
