
from PIL import Image

from app.multimodal.ocr import (
    extract_image_text,
    render_pdf_page,
)

from app.multimodal.vision import analyze_image


IMAGE_TYPES = {"png", "jpg", "jpeg"}


def process_multimodal_document(document):
    file_type = document["file_type"].lower()

    source_path = document["source_path"]

    for section in document["sections"]:

        if not section.get("requires_ocr", False):
            section["extraction_method"] = "NATIVE"
            continue

        try:
            if file_type == "pdf":
                image = render_pdf_page(
                    source_path,
                    section["page"],
                )

            elif file_type in IMAGE_TYPES:
                with Image.open(source_path) as original:
                    image = original.copy()

            else:
                section["ocr_error"] = (
                    "Unsupported OCR format"
                )
                continue

            ocr_result = extract_image_text(image)

            section["text"] = ocr_result["text"]

            section["ocr_confidence"] = (
                ocr_result["ocr_confidence"]
            )

            section["extraction_method"] = "OCR"

            section["requires_ocr"] = (
                not bool(
                    ocr_result["text"].strip()
                )
            )

            vision_result = analyze_image(image)

            section["vision"] = vision_result

            section["ocr_review_required"] = (
                section["requires_ocr"]
                or section["ocr_confidence"] < 0.65
            )

        except Exception as error:
            section["requires_ocr"] = True

            section["ocr_error"] = str(error)

            section["ocr_review_required"] = True

    pending = any(
        section.get("requires_ocr", False)
        for section in document["sections"]
    )

    document["status"] = (
        "OCR_PENDING"
        if pending
        else "EXTRACTED"
    )

    document["ocr_review_required"] = any(
        section.get(
            "ocr_review_required",
            False,
        )
        for section in document["sections"]
    )

    document["multimodal"] = {
        "ocr_sections": sum(
            section.get("extraction_method") == "OCR"
            for section in document["sections"]
        ),
        "native_sections": sum(
            section.get("extraction_method") == "NATIVE"
            for section in document["sections"]
        ),
        "vision_sections": sum(
            section.get("vision", {}).get("status")
            == "COMPLETED"
            for section in document["sections"]
        ),
    }

    return document
