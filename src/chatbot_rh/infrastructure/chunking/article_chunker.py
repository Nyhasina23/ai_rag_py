"""Chunking strategy: one passage per article, detected from each document's own structure."""

import logging
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from chatbot_rh.domain.models import Chunk, Page
from chatbot_rh.domain.ports import Chunker
from chatbot_rh.infrastructure.chunking.headings import (
    Heading,
    is_contents_entry,
    is_table_of_contents,
    parse_heading,
    section_label,
)
from chatbot_rh.infrastructure.chunking.text_windows import TextWindows, chunk_id

logger = logging.getLogger(__name__)

_MIN_HEADINGS = 2


@dataclass(frozen=True, slots=True)
class _Line:
    page: int
    text: str
    heading: Heading | None


@dataclass(slots=True)
class _Segment:
    """The part of a section that sits on one page, so its page number stays exact."""

    page: int
    section: str | None
    lines: list[str] = field(default_factory=list)


class ArticleChunker:
    """Long articles are cut into windows that all repeat the article title. Documents
    without reliable numbered headings are delegated to the fallback strategy."""

    def __init__(self, windows: TextWindows, fallback: Chunker) -> None:
        self._windows = windows
        self._fallback = fallback

    def split(self, pages: Sequence[Page]) -> list[Chunk]:
        lines = _keep_main_numbering([line for page in pages for line in _read_lines(page)])
        if sum(line.heading is not None for line in lines) < _MIN_HEADINGS:
            logger.info("No numbered headings found, using the fallback chunking")
            return self._fallback.split(pages)

        source = pages[0].source
        passages = (
            (segment, text)
            for segment in _segments(lines)
            for text in self._windows.split("\n".join(segment.lines))
        )
        return [
            Chunk(
                id=chunk_id(source, segment.page, index),
                source=source,
                page=segment.page,
                text=f"{segment.section}\n{text}" if segment.section else text,
                section=segment.section,
            )
            for index, (segment, text) in enumerate(passages)
        ]


def _read_lines(page: Page) -> Iterator[_Line]:
    """A heading needs both the wording and the look of one, so that sentences such as
    "article 5 applies" or plain numbered lists are not mistaken for headings."""
    texts = page.text.splitlines()
    if is_table_of_contents(texts):
        yield from (_Line(page.number, t, None) for t in texts if not is_contents_entry(t))
        return
    for index, text in enumerate(texts):
        stands_out = index in page.prominent_lines or text.isupper()
        yield _Line(page.number, text, parse_heading(text) if stands_out else None)


def _keep_main_numbering(lines: Sequence[_Line]) -> list[_Line]:
    """In a document organized in "Article N", a line such as "1. …" is a list item."""
    headings = [line.heading for line in lines if line.heading]
    uses_keywords = sum(heading.is_keyword for heading in headings) >= _MIN_HEADINGS
    return [
        line
        if line.heading is None or line.heading.is_keyword == uses_keywords
        else _Line(line.page, line.text, None)
        for line in lines
    ]


def _segments(lines: Sequence[_Line]) -> Iterator[_Segment]:
    """Start a new segment at each heading and at each page. The heading itself lives in
    the section label, so a heading without body yields nothing."""
    ancestors: list[Heading] = []
    current = _Segment(lines[0].page, None)
    for line in lines:
        if line.heading or line.page != current.page:
            if current.lines:
                yield current
            if line.heading:
                level = line.heading.level
                ancestors = [parent for parent in ancestors if parent.level < level]
                ancestors.append(line.heading)
            current = _Segment(line.page, section_label(ancestors) if ancestors else None)
        if not line.heading:
            current.lines.append(line.text)
    if current.lines:
        yield current
