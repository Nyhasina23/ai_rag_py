"""Turns the raw LLM reply into an Answer, following the conventions set in `system.txt`."""

import logging
import re
from collections.abc import Sequence

from chatbot_rh.domain.models import Answer, Chunk, Citation, RetrievedChunk

logger = logging.getLogger(__name__)

_NO_ANSWER_MARKER = "NO_ANSWER"
_BRACKETS = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def parse_reply(reply: str, passages: Sequence[RetrievedChunk], no_answer_text: str) -> Answer:
    """Sources come from our own passages, never from the LLM, so they cannot be invented."""
    text = reply.strip()
    if text.startswith(_NO_ANSWER_MARKER):
        refusal = text.removeprefix(_NO_ANSWER_MARKER).lstrip(" :.-\n")
        return Answer(text=refusal or no_answer_text, citations=(), is_refusal=True)

    citations = _cited_passages(text, passages)
    if not citations:
        logger.warning("The answer does not cite any passage")
    return Answer(text=text, citations=citations)


def _cited_passages(text: str, passages: Sequence[RetrievedChunk]) -> tuple[Citation, ...]:
    cited = {int(number) for group in _BRACKETS.findall(text) for number in group.split(",")}
    return tuple(
        _to_citation(rank, passage.chunk)
        for rank, passage in enumerate(passages, start=1)
        if rank in cited
    )


def _to_citation(number: int, chunk: Chunk) -> Citation:
    """The article title is already in `section`: the excerpt is what follows it."""
    excerpt = chunk.text.removeprefix(chunk.section or "").strip()
    return Citation(number, chunk.source, chunk.page, chunk.section, excerpt)
