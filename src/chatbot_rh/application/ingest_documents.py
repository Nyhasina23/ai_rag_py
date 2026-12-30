"""Use case: make documents searchable (load → split → embed → index)."""

import logging
from collections.abc import Sequence
from pathlib import Path

from chatbot_rh.domain.models import IngestionReport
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

    def execute(self, paths: Sequence[Path]) -> IngestionReport:
        """Index each document; one document at a time keeps memory bounded."""
        page_count = chunk_count = 0
        for path in paths:
            pages = self._loader.load(path)
            chunks = self._chunker.split(pages)
            if chunks:
                embeddings = self._embedder.embed_documents([chunk.text for chunk in chunks])
                self._store.upsert(chunks, embeddings)
            logger.info("Indexed %s: %d pages, %d chunks", path.name, len(pages), len(chunks))
            page_count += len(pages)
            chunk_count += len(chunks)
        return IngestionReport(documents=len(paths), pages=page_count, chunks=chunk_count)
