
import re
import unicodedata


def clean_text(text):
    if not text:
        return ""

    text = unicodedata.normalize("NFKC", text)

    # Remove invisible characters
    text = re.sub(
        r"[\u200b\u200c\u200d\ufeff]",
        "",
        text,
    )

    # Repair words split across PDF lines
    text = re.sub(
        r"(?<=\w)-[ \t]*\n(?=\w)",
        "",
        text,
    )

    # Normalize line endings
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # Normalize spaces
    text = re.sub(r"[ \t]+", " ", text)

    # Remove unnecessary spaces around lines
    text = "\n".join(
        line.strip()
        for line in text.splitlines()
    )

    # Remove excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


def preprocess_document(document):
    for section in document["sections"]:
        section["clean_text"] = clean_text(
            section["text"]
        )

        section["word_count"] = len(
            section["clean_text"].split()
        )

    document["total_words"] = sum(
        section["word_count"]
        for section in document["sections"]
    )

    return document
