from pathlib import Path

from chatbot_rh.application.ingest_documents import IngestDocuments
from chatbot_rh.domain.models import DocumentReport, Page
from tests.fakes import FakeEmbedder, FakeLoader, InMemoryVectorStore, OneChunkPerPageChunker


def _ingest(pages_by_name: dict[str, list[Page]]) -> tuple[IngestDocuments, InMemoryVectorStore]:
    store = InMemoryVectorStore()
    use_case = IngestDocuments(
        FakeLoader(pages_by_name), OneChunkPerPageChunker(), FakeEmbedder(), store
    )
    return use_case, store


def test_indexes_every_chunk_with_its_embedding() -> None:
    pages = [Page("a.pdf", 1, "hello"), Page("a.pdf", 2, "world!")]
    use_case, store = _ingest({"a.pdf": pages})

    report = use_case.execute([Path("a.pdf")])

    assert report == [DocumentReport("a.pdf", pages=2, chunks=2, sections=0)]
    assert store.items["a.pdf:1"][1] == [5.0]
    assert store.items["a.pdf:2"][0].page == 2


def test_reingesting_does_not_duplicate_chunks() -> None:
    use_case, store = _ingest({"a.pdf": [Page("a.pdf", 1, "hello")]})

    use_case.execute([Path("a.pdf")])
    use_case.execute([Path("a.pdf")])

    assert len(store.items) == 1


def test_reingesting_a_shorter_document_removes_its_outdated_chunks() -> None:
    pages = {"a.pdf": [Page("a.pdf", 1, "one"), Page("a.pdf", 2, "two")]}
    pages["b.pdf"] = [Page("b.pdf", 1, "other")]
    use_case, store = _ingest(pages)
    use_case.execute([Path("a.pdf"), Path("b.pdf")])

    pages["a.pdf"].pop()
    use_case.execute([Path("a.pdf")])

    assert set(store.items) == {"a.pdf:1", "b.pdf:1"}


def test_document_without_text_is_counted_but_not_indexed() -> None:
    use_case, store = _ingest({"empty.pdf": []})

    report = use_case.execute([Path("empty.pdf")])

    assert report == [DocumentReport("empty.pdf", pages=0, chunks=0, sections=0)]
    assert store.items == {}
