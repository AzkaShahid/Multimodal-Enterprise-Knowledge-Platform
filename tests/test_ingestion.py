
from pathlib import Path

import pytest
from PIL import Image

from ingestion.loader import load_document
from ingestion.preprocessor import (
    clean_text,
    preprocess_document,
)
from ingestion.chunker import (
    chunk_text,
    chunk_document,
)


def test_clean_spaces():
    assert clean_text("Hello    World") == "Hello World"


def test_clean_empty_text():
    assert clean_text("") == ""


def test_preserve_financial_values():
    text = "Approved amount: $4,800."
    assert clean_text(text) == text


def test_pdf_hyphen_repair():
    assert clean_text("manage-\nment") == "management"


def test_remove_invisible_characters():
    assert clean_text("Hello\u200bWorld") == "HelloWorld"


def test_empty_chunks():
    assert chunk_text("") == []


def test_short_text_chunk():
    chunks = chunk_text("Enterprise knowledge platform")
    assert len(chunks) == 1


def test_chunk_size():
    text = " ".join(["word"] * 500)

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20,
    )

    assert all(
        chunk["word_count"] <= 100
        for chunk in chunks
    )


def test_chunk_overlap():
    text = " ".join(
        str(i) for i in range(300)
    )

    chunks = chunk_text(
        text,
        chunk_size=100,
        overlap=20,
    )

    first = chunks[0]["text"].split()
    second = chunks[1]["text"].split()

    assert first[-20:] == second[:20]


def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text(
            "sample text",
            chunk_size=100,
            overlap=100,
        )


def test_txt_loading(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("Enterprise policy")

    document = load_document(path)

    assert document["status"] == "EXTRACTED"
    assert document["file_type"] == "txt"


def test_duplicate_identity(tmp_path):
    first = tmp_path / "first.txt"
    second = tmp_path / "second.txt"

    first.write_text("Same content")
    second.write_text("Same content")

    assert (
        load_document(first)["document_id"]
        == load_document(second)["document_id"]
    )


def test_unsupported_file(tmp_path):
    path = tmp_path / "sample.xyz"
    path.write_text("test")

    with pytest.raises(ValueError):
        load_document(path)


def test_image_ocr_pending(tmp_path):
    path = tmp_path / "sample.png"

    Image.new("RGB", (100, 100)).save(path)

    document = load_document(path)

    assert document["status"] == "OCR_PENDING"


def test_preprocessing_pipeline(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("Enterprise    knowledge platform")

    document = preprocess_document(
        load_document(path)
    )

    assert document["total_words"] == 3


def test_chunk_metadata(tmp_path):
    path = tmp_path / "policy.txt"
    path.write_text("Company security policy")

    document = preprocess_document(
        load_document(path)
    )

    chunks = chunk_document(document)

    assert chunks[0]["filename"] == "policy.txt"

    assert (
        chunks[0]["document_id"]
        == document["document_id"]
    )


def test_pdf_ingestion():
    document = load_document(
        Path("data/raw/employee_handbook.pdf")
    )

    assert len(document["sections"]) == 2
    assert document["sections"][0]["page"] == 1
    assert document["sections"][1]["page"] == 2


def test_docx_ingestion():
    document = load_document(
        Path("data/raw/it_security_policy.docx")
    )

    assert "authentication" in (
        document["sections"][0]["text"]
    )


def test_csv_ingestion():
    document = load_document(
        Path("data/raw/inventory_report.csv")
    )

    assert len(document["sections"]) == 5
    assert document["sections"][0]["row"] == 1


def test_chunk_id_stability(tmp_path):
    path = tmp_path / "sample.txt"
    path.write_text("Company knowledge base")

    document = preprocess_document(
        load_document(path)
    )

    first = chunk_document(document)
    second = chunk_document(document)

    assert first == second
