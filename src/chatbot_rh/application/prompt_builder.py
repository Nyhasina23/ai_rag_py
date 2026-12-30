"""Turns a question and its retrieved passages into the prompt sent to the LLM."""

from collections.abc import Sequence
from importlib.resources import files
from string import Template

from chatbot_rh.domain.models import Prompt, RetrievedChunk


def read_prompt(name: str) -> str:
    """Read a template shipped in `application/prompts/`."""
    return files("chatbot_rh.application").joinpath("prompts", name).read_text(encoding="utf-8")


class PromptBuilder:
    """Templates are injected as text so tests and future variants need no file access."""

    def __init__(self, system_template: str, user_template: str) -> None:
        self._system = system_template.strip()
        self._user = Template(user_template)

    @classmethod
    def from_package(cls) -> "PromptBuilder":
        return cls(read_prompt("system.txt"), read_prompt("user.txt"))

    def build(self, question: str, passages: Sequence[RetrievedChunk]) -> Prompt:
        user = self._user.substitute(context=_format_context(passages), question=question.strip())
        return Prompt(system=self._system, user=user.strip())


def _format_context(passages: Sequence[RetrievedChunk]) -> str:
    return "\n\n".join(
        f"[{rank}] (source: {passage.chunk.source}, page {passage.chunk.page})\n"
        f"{passage.chunk.text}"
        for rank, passage in enumerate(passages, start=1)
    )
