import pytest

from app.embeddings.encoder import EMBEDDING_DIMENSION
from app.vectorstore.qdrant_store import QdrantStore


def make_vector(index=0):
    vector = [0.0] * EMBEDDING_DIMENSION
    vector[index] = 1.0
    return vector


def make_chunk(chunk_id, document_id, text, department):
    return {
        "chunk_id": chunk_id,
        "document_id": document_id,
        "filename": f"{document_id}.txt",
        "text": text,
        "department": department,
        "content_type": "source_text",
        "extraction_method": "NATIVE",
        "page": None,
        "row": None,
    }


@pytest.fixture
def store():
    instance = QdrantStore(
        path=":memory:",
        collection_name="integration_tests",
    )

    chunks = [
        make_chunk(
            "chunk-1",
            "hr-doc",
            "Annual leave is 24 days.",
            "HR",
        ),
        make_chunk(
            "chunk-2",
            "finance-doc",
            "Travel reimbursement is $250 per day.",
            "Finance",
        ),
        make_chunk(
            "chunk-3",
            "finance-doc",
            "Invoices require finance approval.",
            "Finance",
        ),
    ]

    instance.upsert_chunks(
        chunks,
        [
            make_vector(0),
            make_vector(1),
            make_vector(1),
        ],
    )

    yield instance
    instance.close()


def test_real_qdrant_index_count(store):
    assert store.count() == 3


def test_get_authorized_document_chunks(store):
    chunks = store.get_document_chunks({"hr-doc"})

    assert len(chunks) == 1

    assert all(
        chunk["document_id"] == "hr-doc"
        for chunk in chunks
    )


def test_empty_permission_returns_no_chunks(store):
    assert store.get_document_chunks(set()) == []


def test_multiple_authorized_documents(store):
    chunks = store.get_document_chunks(
        {"hr-doc", "finance-doc"}
    )

    assert len(chunks) == 3


def test_unknown_document_returns_no_chunks(store):
    assert store.get_document_chunks(
        {"nonexistent"}
    ) == []


def test_dense_search_enforces_permissions(store):
    results = store.search(
        query_vector=make_vector(1),
        allowed_document_ids={"hr-doc"},
        top_k=5,
    )

    assert len(results) == 1

    assert all(
        item["document_id"] == "hr-doc"
        for item in results
    )


def test_dense_search_empty_permissions(store):
    results = store.search(
        query_vector=make_vector(),
        allowed_document_ids=set(),
    )

    assert results == []


def test_delete_document_removes_all_chunks(store):
    store.delete_document("finance-doc")

    assert store.count() == 1

    assert store.get_document_chunks(
        {"finance-doc"}
    ) == []


def test_delete_preserves_unrelated_documents(store):
    store.delete_document("finance-doc")

    chunks = store.get_document_chunks({"hr-doc"})

    assert len(chunks) == 1


def test_delete_nonexistent_document(store):
    store.delete_document("nonexistent")

    assert store.count() == 3


def test_upsert_is_idempotent(store):
    chunk = make_chunk(
        "chunk-1",
        "hr-doc",
        "Updated annual leave policy.",
        "HR",
    )

    store.upsert_chunks(
        [chunk],
        [make_vector()],
    )

    assert store.count() == 3

    chunks = store.get_document_chunks({"hr-doc"})

    assert chunks[0]["text"] == (
        "Updated annual leave policy."
    )


def test_document_chunk_pagination(store):
    chunks = [
        make_chunk(
            f"bulk-{index}",
            "bulk-doc",
            f"Document section {index}",
            "HR",
        )
        for index in range(105)
    ]

    store.upsert_chunks(
        chunks,
        [make_vector() for _ in chunks],
    )

    retrieved = store.get_document_chunks(
        {"bulk-doc"}
    )

    assert len(retrieved) == 105