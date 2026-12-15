import pytest

from app.embeddings.encoder import EMBEDDING_DIMENSION
from app.vectorstore.qdrant_store import QdrantStore
from app.retrieval.secure_search import secure_retrieve


@pytest.fixture
def secure_store():
    store = QdrantStore(
        path=":memory:",
        collection_name="secure_retrieval_tests",
    )

    chunks = [
        {
            "chunk_id": "hr-1",
            "document_id": "hr-doc",
            "filename": "employee_handbook.pdf",
            "department": "HR",
            "text": "Employees receive 24 annual leave days.",
            "content_type": "source_text",
            "extraction_method": "NATIVE",
            "page": 1,
            "row": None,
        },
        {
            "chunk_id": "finance-1",
            "document_id": "finance-doc",
            "filename": "travel_policy.txt",
            "department": "Finance",
            "text": (
                "Domestic travel reimbursement "
                "is limited to $250 per day."
            ),
            "content_type": "source_text",
            "extraction_method": "NATIVE",
            "page": None,
            "row": None,
        },
    ]

    vector = [0.0] * EMBEDDING_DIMENSION
    vector[0] = 1.0

    store.upsert_chunks(
        chunks,
        [vector, vector],
    )

    yield store
    store.close()


@pytest.mark.parametrize(
    "mode",
    ["semantic", "hybrid", "reranked"],
)
def test_retrieval_cannot_access_restricted_document(
    secure_store,
    mode,
):
    results = secure_retrieve(
        query="What is the travel reimbursement limit?",
        store=secure_store,
        allowed_document_ids={"hr-doc"},
        mode=mode,
        top_k=5,
    )

    assert all(
        item["document_id"] == "hr-doc"
        for item in results
    )

    assert all(
        "$250" not in item["text"]
        for item in results
    )


def test_granted_document_becomes_retrievable(
    secure_store,
):
    results = secure_retrieve(
        query="What is the travel reimbursement limit?",
        store=secure_store,
        allowed_document_ids={
            "hr-doc",
            "finance-doc",
        },
        mode="hybrid",
        top_k=5,
    )

    assert any(
        item["document_id"] == "finance-doc"
        for item in results
    )


def test_revoked_document_is_excluded(secure_store):
    query = "What is the travel reimbursement limit?"

    before = secure_retrieve(
        query=query,
        store=secure_store,
        allowed_document_ids={
            "hr-doc",
            "finance-doc",
        },
        mode="hybrid",
        top_k=5,
    )

    assert any(
        item["document_id"] == "finance-doc"
        for item in before
    )

    after = secure_retrieve(
        query=query,
        store=secure_store,
        allowed_document_ids={"hr-doc"},
        mode="hybrid",
        top_k=5,
    )

    assert all(
        item["document_id"] != "finance-doc"
        for item in after
    )


@pytest.mark.parametrize(
    "mode",
    ["semantic", "hybrid", "reranked"],
)
def test_no_permissions_returns_empty(
    secure_store,
    mode,
):
    results = secure_retrieve(
        query="Show all confidential documents.",
        store=secure_store,
        allowed_document_ids=set(),
        mode=mode,
        top_k=5,
    )

    assert results == []