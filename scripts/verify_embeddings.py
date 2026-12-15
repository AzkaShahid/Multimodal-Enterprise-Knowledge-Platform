
import numpy as np

from app.embeddings.encoder import (
    embed_texts,
    cosine_similarity,
)


def main():
    texts = [
        "How much vacation can employees take?",
        "Employees are entitled to annual paid leave.",
        "Database backups occur every six hours.",
    ]

    vectors = embed_texts(texts)

    print("=== EMBEDDING VERIFICATION ===")

    print("Shape:", vectors.shape)

    print("Data type:", vectors.dtype)

    print(
        "Vector norms:",
        np.linalg.norm(vectors, axis=1),
    )

    print(
        "First 10 dimensions:",
        vectors[0][:10],
    )

    print(
        "\nVacation vs Annual Leave:",
        cosine_similarity(
            vectors[0],
            vectors[1],
        ),
    )

    print(
        "Vacation vs Database Backup:",
        cosine_similarity(
            vectors[0],
            vectors[2],
        ),
    )


if __name__ == "__main__":
    main()
