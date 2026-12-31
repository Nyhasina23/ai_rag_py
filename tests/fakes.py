"""In-memory implementations of the ports, for fast and network-free use-case tests."""

from collections.abc import Sequence
from pathlib import Path

from chatbot_rh.domain.models import Chunk, Page, Prompt, RetrievedChunk


class FakeLoader:
    def __init__(self, pages_by_name: dict[str, list[Page]]) -> None:
        self._pages_by_name = pages_by_name

    def load(self, path: Path) -> list[Page]:
        return self._pages_by_name[path.name]


class OneChunkPerPageChunker:
    def split(self, pages: Sequence[Page]) -> list[Chunk]:
        return [Chunk(f"{p.source}:{p.number}", p.source, p.number, p.text) for p in pages]


class FakeEmbedder:
    """Embeds a text as [its length], which is enough to check the data flow."""

    def __init__(self) -> None:
        self.queries: list[str] = []

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [[float(len(text))] for text in texts]

    def embed_query(self, text: str) -> list[float]:
        self.queries.append(text)
        return [float(len(text))]


class InMemoryVectorStore:
    def __init__(self, preset_results: Sequence[RetrievedChunk] = ()) -> None:
        self.items: dict[str, tuple[Chunk, list[float]]] = {}
        self._preset_results = list(preset_results)
        self.searches: list[tuple[list[float], int]] = []

    def delete_source(self, source: str) -> None:
        self.items = {k: v for k, v in self.items.items() if v[0].source != source}

    def upsert(self, chunks: Sequence[Chunk], embeddings: Sequence[Sequence[float]]) -> None:
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            self.items[chunk.id] = (chunk, list(embedding))

    def search(
        self, query_embedding: Sequence[float], top_k: int, sources: Sequence[str] = ()
    ) -> list[RetrievedChunk]:
        self.searches.append((list(query_embedding), top_k))
        results = [r for r in self._preset_results if not sources or r.chunk.source in sources]
        return results[:top_k]


class FakeLLM:
    def __init__(self, reply: str) -> None:
        self._reply = reply
        self.prompts: list[Prompt] = []

    def complete(self, prompt: Prompt) -> str:
        self.prompts.append(prompt)
        return self._reply
