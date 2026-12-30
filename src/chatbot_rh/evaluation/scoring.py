"""Rules deciding whether a passage, a citation or an answer is the expected one."""

import re
from collections.abc import Sequence

from chatbot_rh.domain.models import RetrievedChunk
from chatbot_rh.evaluation.questions import Question

_CITATION_MARKS = re.compile(r"\[[\d\s,]+\]")


def is_expected_place(question: Question, source: str, page: int, section: str | None) -> bool:
    """Page and article must both be right: a correct page with a wrong article misleads."""
    return source == question.source and any(
        page == location.page and _names_section(section, location.section)
        for location in question.locations
    )


def expected_rank(question: Question, passages: Sequence[RetrievedChunk]) -> int | None:
    """Rank, from 1, of the first passage holding the quote that justifies the answer.
    Another part of the right article would not help the LLM."""
    for rank, passage in enumerate(passages, start=1):
        same_source = passage.chunk.source == question.source
        if same_source and question.quote in " ".join(passage.chunk.text.split()):
            return rank
    return None


def contains_facts(question: Question, text: str) -> bool:
    """Citation marks are removed first: "[4]" must not count as the figure 4."""
    plain = " ".join(_CITATION_MARKS.sub(" ", text).split())
    return all(any(_mentions(plain, variant) for variant in group) for group in question.facts)


def _mentions(text: str, variant: str) -> bool:
    """Whole words only, so 5 is not found in 15; a final * accepts any ending."""
    stem = variant.removesuffix("*")
    ending = "" if variant.endswith("*") else r"(?!\w)"
    return re.search(rf"(?<!\w){re.escape(stem)}{ending}", text, re.IGNORECASE) is not None


def _names_section(section: str | None, reference: str | None) -> bool:
    """ "Article 1" names "Chapitre 2, Article 1 : …" but not "Article 15" or "Article 1-2"."""
    if reference is None:
        return True
    pattern = rf"(?:^|, ){re.escape(reference)}(?!\w|[.-]\d)"
    return section is not None and re.search(pattern, section) is not None
