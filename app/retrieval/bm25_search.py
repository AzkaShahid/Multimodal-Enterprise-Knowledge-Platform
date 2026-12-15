
import json
import re

from pathlib import Path
from functools import lru_cache

from rank_bm25 import BM25Okapi


CHUNKS_PATH = Path("data/processed/chunks.json")


def tokenize(text):
    return re.findall(
        r"[a-z0-9]+",
        text.lower()
    )


def load_chunks(path=CHUNKS_PATH):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


class BM25Search:

    def __init__(self, chunks):

        self.chunks = [
            chunk for chunk in chunks
            if chunk.get("text", "").strip()
        ]

        self.corpus = [
            tokenize(chunk["text"])
            for chunk in self.chunks
        ]

        self.model = (
            BM25Okapi(self.corpus)
            if self.corpus
            else None
        )

    def search(
        self,
        query,
        top_k=10,
        department=None,
        filename=None,
        include_vision=False
    ):

        tokens = tokenize(query)

        if not tokens:
            raise ValueError("Query cannot be empty")

        if not 1 <= top_k <= 100:
            raise ValueError("Invalid top_k")

        if self.model is None:
            return []

        scores = self.model.get_scores(tokens)

        results = []

        for index, chunk in enumerate(self.chunks):

            if department and chunk.get(
                "department"
            ) != department:
                continue

            if filename and chunk.get(
                "filename"
            ) != filename:
                continue

            if (
                not include_vision
                and chunk.get(
                    "content_type", "source_text"
                ) != "source_text"
            ):
                continue

            score = float(scores[index])

            if score <= 0:
                continue

            results.append({
                **chunk,
                "score": score,
                "retrieval_method": "bm25"
            })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return [
            {
                **result,
                "rank": rank
            }
            for rank, result in enumerate(
                results[:top_k],
                start=1
            )
        ]


@lru_cache(maxsize=1)
def get_bm25_index():
    return BM25Search(load_chunks())


def bm25_search(
    query,
    top_k=10,
    department=None,
    filename=None,
    include_vision=False
):

    return get_bm25_index().search(
        query=query,
        top_k=top_k,
        department=department,
        filename=filename,
        include_vision=include_vision
    )
