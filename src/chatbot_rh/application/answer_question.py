"""Use case: answer a question from the indexed documents, with citations."""

import logging

from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.application.reply_parser import parse_reply
from chatbot_rh.domain.models import Answer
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
        return parse_reply(self._llm.complete(prompt), passages, self._no_answer_text)
