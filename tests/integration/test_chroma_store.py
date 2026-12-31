from pathlib import Path

import pytest

from chatbot_rh.domain.models import Chunk
from chatbot_rh.infrastructure.vector_stores.chroma_store import ChromaVectorStore

pytestmark = pytest.mark.integration


def test_returns_closest_chunks_first_and_upserts_by_id(tmp_path: Path) -> None:
    store = ChromaVectorStore(tmp_path, "test")
    chunks = [
        Chunk("a", "doc.pdf", 1, "leave", section="Article 1 : Leave"),
        Chunk("b", "doc.pdf", 2, "salary"),
    ]
    store.upsert(chunks, [[1.0, 0.0], [0.0, 1.0]])
    store.upsert(chunks[:1], [[1.0, 0.0]])

    results = store.search([0.9, 0.1], top_k=5)

    assert [r.chunk.id for r in results] == ["a", "b"]
    assert [r.chunk for r in results] == chunks
    assert results[0].score > results[1].score


def test_delete_source_only_removes_that_document(tmp_path: Path) -> None:
    store = ChromaVectorStore(tmp_path, "test")
    store.upsert([Chunk("a", "a.pdf", 1, "x"), Chunk("b", "b.pdf", 1, "y")], [[1.0], [1.0]])

    store.delete_source("a.pdf")

    assert [r.chunk.id for r in store.search([1.0], top_k=5)] == ["b"]


def test_search_on_empty_index_returns_nothing(tmp_path: Path) -> None:
    assert ChromaVectorStore(tmp_path, "empty").search([1.0, 0.0], top_k=3) == []


def test_search_can_be_limited_to_some_documents(tmp_path: Path) -> None:
    store = ChromaVectorStore(tmp_path, "test")
    chunks = [Chunk(name, f"{name}.pdf", 1, name) for name in ("a", "b", "c")]
    store.upsert(chunks, [[1.0, 0.0], [0.9, 0.1], [0.0, 1.0]])

    results = store.search([1.0, 0.0], top_k=5, sources=["b.pdf", "c.pdf"])

    assert [r.chunk.id for r in results] == ["b", "c"]
