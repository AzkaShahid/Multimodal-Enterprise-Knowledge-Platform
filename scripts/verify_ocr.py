
import json

from app.multimodal.ocr import extract_image_file


def main():
    result = extract_image_file(
        "data/raw/purchase_approval.png"
    )

    print("=== OCR RESULT ===")

    print(json.dumps(result, indent=2))

    print("\n=== EXTRACTED TEXT ===")

    print(result["text"])


if __name__ == "__main__":
    main()
