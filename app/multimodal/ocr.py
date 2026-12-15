
import os
import shutil
from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image, ImageOps


def configure_tesseract():
    executable = os.getenv("TESSERACT_CMD")

    if executable:
        pytesseract.pytesseract.tesseract_cmd = executable
        return

    if shutil.which("tesseract"):
        pytesseract.pytesseract.tesseract_cmd = "tesseract"
        return

    windows_path = Path(
        r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    )

    if windows_path.exists():
        pytesseract.pytesseract.tesseract_cmd = str(
            windows_path
        )
        return

    raise RuntimeError(
        "Tesseract OCR is not installed or configured."
    )


def preprocess_image(image):
    image = ImageOps.exif_transpose(image)

    image = ImageOps.grayscale(image)

    image = ImageOps.autocontrast(image)

    if image.width < 1200:
        scale = 1200 / image.width

        image = image.resize(
            (
                int(image.width * scale),
                int(image.height * scale),
            ),
            Image.Resampling.LANCZOS,
        )

    return image


def extract_image_text(image, language="eng"):
    configure_tesseract()

    prepared = preprocess_image(image)

    result = pytesseract.image_to_data(
        prepared,
        lang=language,
        config="--oem 3 --psm 6",
        output_type=pytesseract.Output.DICT,
        timeout=60,
    )

    lines = {}
    confidences = []

    for index, word in enumerate(result["text"]):
        word = word.strip()

        confidence = float(result["conf"][index])

        if not word or confidence < 0:
            continue

        line_key = (
            result["block_num"][index],
            result["par_num"][index],
            result["line_num"][index],
        )

        lines.setdefault(line_key, []).append(word)

        confidences.append(confidence)

    text = "\n".join(
        " ".join(words)
        for words in lines.values()
    )

    average_confidence = (
        sum(confidences) / len(confidences)
        if confidences
        else 0.0
    )

    return {
        "text": text,
        "ocr_confidence": round(
            average_confidence / 100,
            4,
        ),
        "word_count": len(confidences),
        "extraction_method": "OCR",
    }


def extract_image_file(file_path):
    with Image.open(file_path) as image:
        return extract_image_text(image)


def render_pdf_page(file_path, page_number, dpi=200):
    with pymupdf.open(file_path) as document:
        if not 1 <= page_number <= len(document):
            raise ValueError("Invalid PDF page number")

        page = document[page_number - 1]

        pixmap = page.get_pixmap(
            dpi=dpi,
            colorspace=pymupdf.csRGB,
            alpha=False,
        )

        return Image.frombytes(
            "RGB",
            (pixmap.width, pixmap.height),
            pixmap.samples,
        )


def extract_pdf_page_text(file_path, page_number):
    image = render_pdf_page(
        file_path,
        page_number,
    )

    return extract_image_text(image)
