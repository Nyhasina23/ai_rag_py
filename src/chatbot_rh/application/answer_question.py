"""Use case: answer a question from the indexed documents, with citations."""

import logging
from collections.abc import Sequence

from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.domain.models import Answer, Citation, RetrievedChunk
from chatbot_rh.domain.ports import Embedder, LLMClient, VectorStore

logger = logging.getLogger(__name__)


class AnswerQuestion:
    def __init__(
        self,
        embedder: Embedder,
        store: VectorStore,
        llm: LLMClient,
        prompt_builder: PromptBuilder,
        top_k: int,
        no_answer_text: str,
    ) -> None:
        self._embedder = embedder
        self._store = store
        self._llm = llm
        self._prompt_builder = prompt_builder
        self._top_k = top_k
        self._no_answer_text = no_answer_text.strip()

    def execute(self, question: str) -> Answer:
        """Retrieve, generate, cite. Skips the LLM call when nothing is indexed,
        which saves the free-tier quota."""
        passages = self._store.search(self._embedder.embed_query(question), self._top_k)
        logger.info("Retrieved %d passages for the question", len(passages))
        if not passages:
            return Answer(text=self._no_answer_text, citations=())

        prompt = self._prompt_builder.build(question, passages)
        text = self._llm.complete(prompt).strip()
        return Answer(text=text, citations=_unique_citations(passages))


def _unique_citations(passages: Sequence[RetrievedChunk]) -> tuple[Citation, ...]:
    """Distinct (source, page) pairs, in retrieval order."""
    citations = (Citation(p.chunk.source, p.chunk.page) for p in passages)
    return tuple(dict.fromkeys(citations))
