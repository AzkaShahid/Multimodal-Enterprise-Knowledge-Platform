
import os
from pathlib import Path
from functools import lru_cache

import numpy as np


os.environ.setdefault(
    "HF_HOME",
    str(
        Path("models/huggingface").resolve()
    ),
)

from sentence_transformers import SentenceTransformer


MODEL_NAME = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

EMBEDDING_DIMENSION = 384


@lru_cache(maxsize=1)
def load_embedding_model():
    model = SentenceTransformer(
        MODEL_NAME,
        device="cpu",
    )

    dimension = (
        model.get_embedding_dimension()
    )

    if dimension != EMBEDDING_DIMENSION:
        raise ValueError(
            "Unexpected embedding dimension"
        )

    return model


def embed_texts(texts, batch_size=16):
    if not texts:
        return np.empty(
            (0, EMBEDDING_DIMENSION),
            dtype=np.float32,
        )

    if any(
        not isinstance(text, str)
        or not text.strip()
        for text in texts
    ):
        raise ValueError(
            "All texts must be non-empty strings"
        )

    model = load_embedding_model()

    # Reject overlong inputs rather than silently
    # truncating important source information.
    for text in texts:
        tokens = model.tokenizer(
            text,
            add_special_tokens=True,
            truncation=False,
            verbose=False,
        )["input_ids"]

        if len(tokens) > model.max_seq_length:
            raise ValueError(
                "Text exceeds embedding token limit. "
                "Reduce the document chunk size."
            )

    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    return embeddings.astype(np.float32)


def embed_text(text):
    return embed_texts([text])[0]


def cosine_similarity(vector_a, vector_b):
    a = np.asarray(vector_a)

    b = np.asarray(vector_b)

    denominator = (
        np.linalg.norm(a)
        * np.linalg.norm(b)
    )

    if denominator == 0:
        raise ValueError(
            "Cannot compare zero vectors"
        )

    return float(
        np.clip(
            np.dot(a, b) / denominator,
            -1.0,
            1.0,
        )
    )
