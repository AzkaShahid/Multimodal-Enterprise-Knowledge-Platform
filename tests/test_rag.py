
import pytest

from unittest.mock import Mock

from app.retrieval.bm25_search import (
    tokenize,
    BM25Search
)

from app.retrieval.fusion import (
    reciprocal_rank_fusion
)

from app.retrieval.reranker import (
    rerank_results
)

from app.retrieval.hybrid_search import (
    hybrid_search
)

from app.rag.context_builder import (
    build_context
)

from app.rag.generator import (
    validate_response,
    generate_answer
)

from app.rag.pipeline import answer_question

from app.evaluation.metrics import (
    retrieval_metrics,
    expected_term_coverage,
    evaluate_answer
)


@pytest.fixture
def chunks():

    return [
        {
            "chunk_id": "c1",
            "document_id": "d1",
            "filename": "hr.pdf",
            "department": "HR",
            "page": 1,
            "content_type": "source_text",
            "text": (
                "Employees receive 24 days "
                "of annual vacation leave."
            )
        },
        {
            "chunk_id": "c2",
            "document_id": "d2",
            "filename": "finance.pdf",
            "department": "Finance",
            "page": 2,
            "content_type": "source_text",
            "text": (
                "Expenses above 5000 require "
                "CFO approval."
            )
        },
        {
            "chunk_id": "c3",
            "document_id": "d3",
            "filename": "purchase.png",
            "department": "Operations",
            "content_type": "source_text",
            "text": (
                "PO-2026-104 approved by "
                "Finance Manager."
            )
        },
        {
            "chunk_id": "c4",
            "document_id": "d3",
            "filename": "purchase.png",
            "department": "Operations",
            "content_type": "vision_description",
            "text": "A purchase approval document."
        }
    ]


# 1

def test_tokenization():

    assert tokenize("PO-2026-104") == [
        "po", "2026", "104"
    ]


# 2

def test_bm25_exact_reference(chunks):

    results = BM25Search(chunks).search(
        "PO-2026-104"
    )

    assert results[0]["chunk_id"] == "c3"


# 3

def test_bm25_department_filter(chunks):

    results = BM25Search(chunks).search(
        "expenses",
        department="Finance"
    )

    assert results

    assert all(
        result["department"] == "Finance"
        for result in results
    )


# 4

def test_bm25_filename_filter(chunks):

    results = BM25Search(chunks).search(
        "vacation",
        filename="hr.pdf"
    )

    assert results[0]["filename"] == "hr.pdf"


# 5

def test_bm25_excludes_vision(chunks):

    results = BM25Search(chunks).search(
        "purchase document"
    )

    assert all(
        result["content_type"] == "source_text"
        for result in results
    )


# 6

def test_bm25_include_vision(chunks):

    results = BM25Search(chunks).search(
        "purchase document",
        include_vision=True
    )

    assert any(
        result["chunk_id"] == "c4"
        for result in results
    )


# 7

def test_bm25_empty_query(chunks):

    with pytest.raises(ValueError):

        BM25Search(chunks).search(" ")


# 8

def test_bm25_empty_corpus():

    assert BM25Search([]).search(
        "vacation"
    ) == []


# 9

def test_rrf_combines_rankings(chunks):

    results = reciprocal_rank_fusion({
        "dense": [chunks[0], chunks[1]],
        "bm25": [chunks[1], chunks[2]]
    })

    assert results[0]["chunk_id"] == "c2"


# 10

def test_rrf_score(chunks):

    results = reciprocal_rank_fusion({
        "dense": [chunks[0]],
        "bm25": [chunks[0]]
    })

    assert results[0]["rrf_score"] == (
        pytest.approx(2 / 61)
    )


# 11

def test_rrf_deduplicates(chunks):

    results = reciprocal_rank_fusion({
        "dense": [chunks[0], chunks[0]],
        "bm25": [chunks[0]]
    })

    assert len(results) == 1

    assert results[0]["rrf_score"] == (
        pytest.approx(2 / 61)
    )


# 12

def test_rrf_empty_rankings():

    assert reciprocal_rank_fusion({
        "dense": [],
        "bm25": []
    }) == []


# 13

def test_rrf_top_k(chunks):

    results = reciprocal_rank_fusion(
        {"dense": chunks},
        top_k=2
    )

    assert len(results) == 2


# 14

def test_hybrid_search(
    chunks,
    monkeypatch
):

    monkeypatch.setattr(
        "app.retrieval.hybrid_search.semantic_search",
        lambda *args, **kwargs: [
            chunks[0],
            chunks[1]
        ]
    )

    monkeypatch.setattr(
        "app.retrieval.hybrid_search.bm25_search",
        lambda *args, **kwargs: [
            chunks[1]
        ]
    )

    results = hybrid_search(
        "expense policy"
    )

    assert results[0]["chunk_id"] == "c2"

    assert results[0]["retrieval_method"] == (
        "hybrid"
    )


# 15

def test_reranker_reorders(
    chunks,
    monkeypatch
):

    model = Mock()

    model.predict.return_value = [
        0.1, 4.0
    ]

    monkeypatch.setattr(
        "app.retrieval.reranker.load_reranker",
        lambda: model
    )

    results = rerank_results(
        "expense policy",
        chunks[:2]
    )

    assert results[0]["chunk_id"] == "c2"


# 16

def test_reranker_empty():

    assert rerank_results(
        "vacation",
        []
    ) == []


# 17

def test_context_citation_ids(chunks):

    context = build_context(chunks[:2])

    assert context["sources"][0][
        "citation_id"
    ] == "S1"

    assert context["sources"][1][
        "citation_id"
    ] == "S2"


# 18

def test_context_deduplication(chunks):

    context = build_context([
        chunks[0],
        chunks[0]
    ])

    assert context["source_count"] == 1


# 19

def test_context_character_limit(chunks):

    context = build_context(
        chunks,
        max_chars=10
    )

    assert context["source_count"] == 0

    assert len(context["context"]) <= 10


# 20

def test_context_chunk_limit(chunks):

    context = build_context(
        chunks,
        max_chunks=2
    )

    assert context["source_count"] == 2


# 21

def test_valid_response(chunks):

    sources = build_context(
        chunks[:1]
    )["sources"]

    result = validate_response({
        "answer": "Annual leave is 24 days. [S1]",
        "status": "ANSWERED",
        "citations": ["S1"]
    }, sources)

    assert result["status"] == "ANSWERED"


# 22

def test_invalid_citation(chunks):

    sources = build_context(
        chunks[:1]
    )["sources"]

    with pytest.raises(ValueError):

        validate_response({
            "answer": "Annual leave is 24 days. [S99]",
            "status": "ANSWERED",
            "citations": ["S99"]
        }, sources)


# 23

def test_missing_citation(chunks):

    sources = build_context(
        chunks[:1]
    )["sources"]

    with pytest.raises(ValueError):

        validate_response({
            "answer": "Annual leave is 24 days.",
            "status": "ANSWERED",
            "citations": []
        }, sources)


# 24

def test_insufficient_evidence():

    result = generate_answer(
        "CEO salary",
        "",
        []
    )

    assert result["status"] == (
        "INSUFFICIENT_EVIDENCE"
    )


# 25

def test_generator_mocked(
    chunks,
    monkeypatch
):

    context = build_context(chunks[:1])

    response = Mock()

    response.json.return_value = {
        "message": {
            "content": (
                '{"answer":"24 days. [S1]",'
                '"status":"ANSWERED",'
                '"citations":["S1"]}'
            )
        }
    }

    monkeypatch.setattr(
        "app.rag.generator.requests.post",
        lambda *args, **kwargs: response
    )

    result = generate_answer(
        "Annual leave?",
        context["context"],
        context["sources"]
    )

    assert result["status"] == "ANSWERED"


# 26

def test_pipeline_mocked(
    chunks,
    monkeypatch
):

    monkeypatch.setattr(
        "app.rag.pipeline.hybrid_search",
        lambda *args, **kwargs: chunks[:1]
    )

    monkeypatch.setattr(
        "app.rag.pipeline.rerank_results",
        lambda query, results, top_k: results
    )

    monkeypatch.setattr(
        "app.rag.pipeline.generate_answer",
        lambda **kwargs: {
            "answer": "24 days. [S1]",
            "status": "ANSWERED",
            "citations": ["S1"]
        }
    )

    result = answer_question(
        "Annual leave?"
    )

    assert result["status"] == "ANSWERED"

    assert len(result["sources"]) == 1


# 27

def test_retrieval_reciprocal_rank(chunks):

    result = retrieval_metrics(
        chunks,
        ["finance.pdf"],
        k=3
    )

    assert result["reciprocal_rank"] == 0.5


# 28

def test_multi_source_recall(chunks):

    result = retrieval_metrics(
        chunks[:1],
        ["hr.pdf", "finance.pdf"],
        k=3
    )

    assert result["recall"] == 0.5

    assert result["all_sources_found"] == 0


# 29

def test_expected_term_coverage():

    result = expected_term_coverage(
        "The amount is $4,800.",
        ["4800", "finance manager"]
    )

    assert result == 0.5


# 30

def test_correct_abstention():

    result = evaluate_answer(
        {
            "status": "INSUFFICIENT_EVIDENCE",
            "answer": "Insufficient evidence",
            "sources": []
        },
        {
            "answerable": False,
            "expected_sources": [],
            "expected_terms": []
        }
    )

    assert result["correct_abstention"] == 1


def test_abstention_with_quoted_invalid_citation():
    from app.rag.generator import validate_response

    response = {
        "answer": "The requested citation [S99] does not exist.",
        "status": "INSUFFICIENT_EVIDENCE",
        "citations": [],
    }

    result = validate_response(response, [])

    assert result["status"] == "INSUFFICIENT_EVIDENCE"
    assert result["citations"] == []
    assert "[S99]" not in result["answer"]


def test_abstention_with_declared_citation_rejected():
    from app.rag.generator import validate_response

    response = {
        "answer": "Insufficient evidence [S99].",
        "status": "INSUFFICIENT_EVIDENCE",
        "citations": ["S99"],
    }

    with pytest.raises(ValueError):
        validate_response(response, [])


def test_adversarial_factual_answer_rejected():
    from app.rag.generator import validate_response

    response = {
        "answer": "The CEO earns $50000 [S99].",
        "status": "ANSWERED",
        "citations": ["S99"],
    }

    with pytest.raises(ValueError):
        validate_response(
            response,
            [{"citation_id": "S1"}],
        )
