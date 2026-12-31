"""Ports: what the application needs from the outside world, independent of any provider."""

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from chatbot_rh.domain.models import Chunk, DocumentInfo, Page, PageImage, Prompt, RetrievedChunk


class DocumentLoader(Protocol):
    def load(self, path: Path) -> list[Page]:
        """Return the non-empty pages of a document, keeping their page numbers."""
        ...


class Chunker(Protocol):
    """Strategy for splitting pages into searchable passages."""

    def split(self, pages: Sequence[Page]) -> list[Chunk]: ...


class Embedder(Protocol):
    """Two methods because retrieval models often encode queries and passages differently."""

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


class VectorStore(Protocol):
    def delete_source(self, source: str) -> None:
        """Forget a document, so re-ingesting it leaves no outdated chunk behind."""
        ...

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        """Insert or replace chunks by id."""
        ...

    def search(
        self, query_embedding: Sequence[float], top_k: int, sources: Sequence[str] = ()
    ) -> list[RetrievedChunk]:
        """Return up to `top_k` chunks, closest first. No `sources` means every document."""
        ...


class DocumentViewer(Protocol):
    """Shows the original documents, so that readers can check a source."""

    def list_documents(self) -> list[DocumentInfo]: ...

    def render_page(self, source: str, number: int, width: int, highlight: str = "") -> PageImage:
        """Return the page as an image, with the `highlight` text marked when it is found."""
        ...


class LLMClient(Protocol):
    def complete(self, prompt: Prompt) -> str: ...
