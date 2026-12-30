"""Embedder adapter running a sentence-transformers model locally on CPU."""

from collections.abc import Sequence

from sentence_transformers import SentenceTransformer

from chatbot_rh.domain.errors import EmbeddingError


class SentenceTransformerEmbedder:
    """Prefixes are configurable because some models (e5) need "query: " / "passage: "
    while others expect raw text."""

    def __init__(self, model_name: str, query_prefix: str, document_prefix: str) -> None:
        try:
            self._model = SentenceTransformer(model_name, device="cpu")
        except (OSError, ValueError) as error:
            raise EmbeddingError(f"Cannot load embedding model {model_name}: {error}") from error
        self._query_prefix = query_prefix
        self._document_prefix = document_prefix

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return self._encode([self._document_prefix + text for text in texts])

    def embed_query(self, text: str) -> list[float]:
        return self._encode([self._query_prefix + text])[0]

    def _encode(self, texts: list[str]) -> list[list[float]]:
        try:
            vectors = self._model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
        except RuntimeError as error:
            raise EmbeddingError(f"Embedding failed: {error}") from error
        return [[float(value) for value in vector] for vector in vectors]
