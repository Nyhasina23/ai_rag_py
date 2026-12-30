"""Use case: find the passages most likely to answer a question."""

import logging

from chatbot_rh.domain.models import RetrievedChunk
from chatbot_rh.domain.ports import Embedder, VectorStore

logger = logging.getLogger(__name__)


class RetrievePassages:
    """Separate from the answer so that search quality can be measured without any LLM call."""

    def __init__(self, embedder: Embedder, store: VectorStore, top_k: int) -> None:
        self._embedder = embedder
        self._store = store
        self._top_k = top_k

    def execute(self, question: str) -> list[RetrievedChunk]:
        passages = self._store.search(self._embedder.embed_query(question), self._top_k)
        logger.debug("Retrieved %d passages for the question", len(passages))
        return passages
