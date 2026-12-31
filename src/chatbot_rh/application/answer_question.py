"""Use case: answer a question from the indexed documents, with citations."""

from collections.abc import Sequence

from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.application.reply_parser import parse_reply
from chatbot_rh.application.retrieve_passages import RetrievePassages
from chatbot_rh.domain.models import Answer
from chatbot_rh.domain.ports import LLMClient


class AnswerQuestion:
    def __init__(
        self,
        retrieve: RetrievePassages,
        llm: LLMClient,
        prompt_builder: PromptBuilder,
        no_answer_text: str,
    ) -> None:
        self._retrieve = retrieve
        self._llm = llm
        self._prompt_builder = prompt_builder
        self._no_answer_text = no_answer_text.strip()

    def execute(self, question: str, sources: Sequence[str] = ()) -> Answer:
        """Retrieve, generate, cite. Skips the LLM call when nothing is indexed,
        which saves the free-tier quota."""
        passages = self._retrieve.execute(question, sources)
        if not passages:
            return Answer(text=self._no_answer_text, citations=(), is_refusal=True)

        prompt = self._prompt_builder.build(question, passages)
        return parse_reply(self._llm.complete(prompt), passages, self._no_answer_text)
