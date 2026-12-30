"""Use case: make documents searchable (load → split → embed → index)."""

import logging
from collections.abc import Sequence
from pathlib import Path

from chatbot_rh.domain.models import DocumentReport
from chatbot_rh.domain.ports import Chunker, DocumentLoader, Embedder, VectorStore

logger = logging.getLogger(__name__)


class IngestDocuments:
    def __init__(
        self,
        loader: DocumentLoader,
        chunker: Chunker,
        embedder: Embedder,
        store: VectorStore,
    ) -> None:
        self._loader = loader
        self._chunker = chunker
        self._embedder = embedder
        self._store = store

    def execute(self, paths: Sequence[Path]) -> list[DocumentReport]:
        """Index each document; one document at a time keeps memory bounded."""
        return [self._ingest(path) for path in paths]

    def _ingest(self, path: Path) -> DocumentReport:
        pages = self._loader.load(path)
        chunks = self._chunker.split(pages)
        embeddings = self._embedder.embed_documents([c.text for c in chunks]) if chunks else []
        self._store.delete_source(path.name)
        if chunks:
            self._store.upsert(chunks, embeddings)
        logger.info("Indexed %s: %d pages, %d chunks", path.name, len(pages), len(chunks))
        sections = {chunk.section for chunk in chunks if chunk.section}
        return DocumentReport(path.name, len(pages), len(chunks), len(sections))
