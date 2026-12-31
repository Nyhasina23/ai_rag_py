"""VectorStore adapter backed by a persistent Chroma collection."""

from collections.abc import Sequence
from pathlib import Path
from typing import Literal

import chromadb
from chromadb.api.types import Metadata, QueryResult, Where
from chromadb.config import Settings as ChromaSettings
from chromadb.errors import ChromaError

from chatbot_rh.domain.errors import VectorStoreError
from chatbot_rh.domain.models import Chunk, RetrievedChunk


class ChromaVectorStore:
    """Embeddings are computed by our Embedder, never by Chroma, so the embedding
    model stays a config choice. Cosine distance matches normalized embeddings."""

    def __init__(self, index_dir: Path, collection_name: str) -> None:
        try:
            client = chromadb.PersistentClient(
                path=str(index_dir), settings=ChromaSettings(anonymized_telemetry=False)
            )
            self._collection = client.get_or_create_collection(
                collection_name, metadata={"hnsw:space": "cosine"}, embedding_function=None
            )
        except (ChromaError, ValueError) as error:
            raise VectorStoreError(f"Cannot open Chroma index in {index_dir}: {error}") from error

    def delete_source(self, source: str) -> None:
        try:
            self._collection.delete(where={"source": source})
        except (ChromaError, ValueError) as error:
            raise VectorStoreError(f"Cannot remove {source} from the index: {error}") from error

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        vectors: list[Sequence[float]] = list(embeddings)
        try:
            self._collection.upsert(
                ids=[chunk.id for chunk in chunks],
                embeddings=vectors,
                documents=[chunk.text for chunk in chunks],
                metadatas=[_to_metadata(chunk) for chunk in chunks],
            )
        except (ChromaError, ValueError) as error:
            raise VectorStoreError(f"Cannot index chunks: {error}") from error

    def search(
        self, query_embedding: Sequence[float], top_k: int, sources: Sequence[str] = ()
    ) -> list[RetrievedChunk]:
        queries: list[Sequence[float]] = [query_embedding]
        where = _only_from(sources) if sources else None
        try:
            result = self._collection.query(
                query_embeddings=queries,
                n_results=top_k,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
        except (ChromaError, ValueError) as error:
            raise VectorStoreError(f"Search failed: {error}") from error
        return _to_retrieved_chunks(result)


def _only_from(sources: Sequence[str]) -> Where:
    allowed: dict[Literal["$in", "$nin"], list[str | int | float | bool]] = {"$in": list(sources)}
    return {"source": allowed}


def _to_metadata(chunk: Chunk) -> Metadata:
    """Chroma has no null value: the section is left out when unknown."""
    metadata: dict[str, str | int] = {"source": chunk.source, "page": chunk.page}
    if chunk.section:
        metadata["section"] = chunk.section
    return metadata


def _to_retrieved_chunks(result: QueryResult) -> list[RetrievedChunk]:
    """Chroma returns one list per query; we always send a single query."""
    documents, metadatas, distances = (
        result["documents"],
        result["metadatas"],
        result["distances"],
    )
    if documents is None or metadatas is None or distances is None:
        raise VectorStoreError("Chroma returned an incomplete search result")
    rows = zip(result["ids"][0], documents[0], metadatas[0], distances[0], strict=True)
    return [
        RetrievedChunk(_to_chunk(chunk_id, text, meta), score=1.0 - float(distance))
        for chunk_id, text, meta, distance in rows
    ]


def _to_chunk(chunk_id: str, text: str, metadata: Metadata) -> Chunk:
    source, page = metadata.get("source"), metadata.get("page")
    if not isinstance(source, str) or not isinstance(page, int):
        raise VectorStoreError(f"Chunk {chunk_id} has invalid metadata: {metadata}")
    section = metadata.get("section")
    return Chunk(chunk_id, source, page, text, section if isinstance(section, str) else None)
