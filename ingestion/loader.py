
import hashlib
from pathlib import Path

import pymupdf
import pandas as pd
from docx import Document
from PIL import Image


SUPPORTED_FORMATS = {
    ".pdf",
    ".docx",
    ".csv",
    ".txt",
    ".png",
    ".jpg",
    ".jpeg",
}


def generate_document_id(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()[:24]


def load_pdf(path):
    pages = []

    with pymupdf.open(path) as document:
        for index, page in enumerate(document):
            text = page.get_text()

            pages.append({
                "page": index + 1,
                "text": text,
                "requires_ocr": not bool(text.strip()),
            })

    return pages


def load_docx(path):
    document = Document(path)

    sections = [
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    ]

    for table in document.tables:
        for row in table.rows:
            sections.append(
                " | ".join(
                    cell.text for cell in row.cells
                )
            )

    return [{
        "page": None,
        "text": "\n".join(sections),
        "requires_ocr": False,
    }]


def load_csv(path):
    dataframe = pd.read_csv(path)

    records = []

    for index, row in dataframe.iterrows():
        text = " | ".join(
            f"{column}: {value}"
            for column, value in row.items()
        )

        records.append({
            "page": None,
            "row": int(index) + 1,
            "text": text,
            "requires_ocr": False,
        })

    return records


def load_txt(path):
    return [{
        "page": None,
        "text": path.read_text(encoding="utf-8"),
        "requires_ocr": False,
    }]


def load_image(path):
    with Image.open(path) as image:
        width, height = image.size
        image.verify()

    return [{
        "page": None,
        "text": "",
        "requires_ocr": True,
        "image_path": str(path),
        "width": width,
        "height": height,
    }]


LOADERS = {
    ".pdf": load_pdf,
    ".docx": load_docx,
    ".csv": load_csv,
    ".txt": load_txt,
    ".png": load_image,
    ".jpg": load_image,
    ".jpeg": load_image,
}


def load_document(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(path)

    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise ValueError(
            f"Unsupported file format: {extension}"
        )

    sections = LOADERS[extension](path)

    requires_ocr = any(
        section["requires_ocr"]
        for section in sections
    )

    return {
        "document_id": generate_document_id(path),
        "filename": path.name,
        "source_path": str(path),
        "file_type": extension[1:],
        "file_size": path.stat().st_size,
        "status": (
            "OCR_PENDING"
            if requires_ocr
            else "EXTRACTED"
        ),
        "sections": sections,
    }
