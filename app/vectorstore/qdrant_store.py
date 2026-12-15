
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL

from qdrant_client import QdrantClient
from qdrant_client import models

from app.embeddings.encoder import (
    EMBEDDING_DIMENSION,
    MODEL_NAME,
)
from qdrant_client import models

DATABASE_PATH = Path("data/vector_db")

COLLECTION_NAME = "enterprise_knowledge_v1"


def generate_point_id(chunk_id):
    return str(
        uuid5(
            NAMESPACE_URL,
            f"nexus-ai:{chunk_id}",
        )
    )


class QdrantStore:

    def __init__(
        self,
        path=DATABASE_PATH,
        collection_name=COLLECTION_NAME,
    ):
        self.collection_name = collection_name

        if str(path) == ":memory:":
            self.client = QdrantClient(":memory:")
        else:
            Path(path).mkdir(
                parents=True,
                exist_ok=True,
            )

            self.client = QdrantClient(
                path=str(path)
            )

        self.ensure_collection()

    def ensure_collection(self):
        if not self.client.collection_exists(
            self.collection_name
        ):
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=models.VectorParams(
                    size=EMBEDDING_DIMENSION,
                    distance=models.Distance.COSINE,
                ),
            )

        info = self.client.get_collection(
            self.collection_name
        )

        config = info.config.params.vectors

        if (
            config.size != EMBEDDING_DIMENSION
            or config.distance != models.Distance.COSINE
        ):
            raise ValueError(
                "Incompatible collection configuration"
            )

    def upsert_chunks(self, chunks, embeddings):
        if len(chunks) != len(embeddings):
            raise ValueError(
                "Chunk and embedding counts differ"
            )

        if not chunks:
            return 0

        points = []

        for chunk, vector in zip(
            chunks,
            embeddings,
        ):
            if len(vector) != EMBEDDING_DIMENSION:
                raise ValueError(
                    "Invalid embedding dimension"
                )

            payload = {
                **chunk,
                "embedding_model": MODEL_NAME,
            }

            points.append(
                models.PointStruct(
                    id=generate_point_id(
                        chunk["chunk_id"]
                    ),
                    vector=[
                        float(value)
                        for value in vector
                    ],
                    payload=payload,
                )
            )

        self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True,
        )

        return len(points)

    def search(
        self,
        query_vector,
        top_k=5,
        department=None,
        filename=None,
        include_vision=False,
        score_threshold=None,
        allowed_document_ids=None,
    ):
        if not 1 <= top_k <= 100:
            raise ValueError(
                "top_k must be between 1 and 100"
            )

        conditions = []

        if department:
            conditions.append(
                models.FieldCondition(
                    key="department",
                    match=models.MatchValue(
                        value=department
                    ),
                )
            )

        if filename:
            conditions.append(
                models.FieldCondition(
                    key="filename",
                    match=models.MatchValue(
                        value=filename
                    ),
                )
            )

        if not include_vision:
            conditions.append(
                models.FieldCondition(
                    key="content_type",
                    match=models.MatchValue(
                        value="source_text"
                    ),
                )
            )

        if allowed_document_ids is not None:
            if not allowed_document_ids:
                return []

            conditions.append(
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchAny(
                        any=sorted(allowed_document_ids)
                    ),
                )
            )

        query_filter = (
            models.Filter(must=conditions)
            if conditions
            else None
        )

        response = self.client.query_points(
            collection_name=self.collection_name,
            query=[
                float(value)
                for value in query_vector
            ],
            query_filter=query_filter,
            limit=top_k,
            score_threshold=score_threshold,
            with_payload=True,
            with_vectors=False,
        )

        return [
            {
                **(point.payload or {}),
                "point_id": str(point.id),
                "score": float(point.score),
            }
            for point in response.points
        ]

    def count(self):
        return self.client.count(
            collection_name=self.collection_name,
            exact=True,
        ).count

    def synchronize(self, active_chunk_ids):
        active_ids = {
            generate_point_id(chunk_id)
            for chunk_id in active_chunk_ids
        }

        stale_ids = []
        offset = None

        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=100,
                offset=offset,
                with_payload=False,
                with_vectors=False,
            )

            stale_ids.extend(
                point.id
                for point in points
                if str(point.id) not in active_ids
            )

            if offset is None:
                break

        if stale_ids:
            self.client.delete(
                collection_name=self.collection_name,
                points_selector=models.PointIdsList(
                    points=stale_ids
                ),
                wait=True,
            )

        return len(stale_ids)

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):
        self.close()

    def delete_document(self, document_id):
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=models.FilterSelector(
                filter=models.Filter(
                    must=[
                        models.FieldCondition(
                            key="document_id",
                            match=models.MatchValue(
                                value=document_id
                            ),
                        )
                    ]
                )
            ),
            wait=True,
        )

    def get_document_chunks(self, document_ids):
        if not document_ids:
            return []

        document_filter = models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchAny(
                        any=sorted(document_ids)
                    ),
                )
            ]
        )

        chunks = []
        offset = None

        while True:
            points, next_offset = self.client.scroll(
                collection_name=self.collection_name,
                scroll_filter=document_filter,
                limit=100,
                offset=offset,
                with_payload=True,
                with_vectors=False,
            )

            for point in points:
                if point.payload:
                    chunks.append(point.payload)

            if next_offset is None:
                break

            offset = next_offset

        return chunks