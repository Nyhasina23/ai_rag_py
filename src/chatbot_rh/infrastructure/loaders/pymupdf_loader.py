"""DocumentLoader adapter for PDF files, based on PyMuPDF."""

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pymupdf

from chatbot_rh.domain.errors import DocumentLoadError
from chatbot_rh.domain.models import Page
from chatbot_rh.infrastructure.loaders.page_layout import (
    LayoutLine,
    body_style,
    is_prominent,
    without_running_lines,
)
from chatbot_rh.infrastructure.loaders.reading_order import in_reading_order

_MARGIN_RATIO = 0.1


class PyMuPdfLoader:
    """Keeps line breaks and the lines that stand out: chunkers need them to find headings."""

    def load(self, path: Path) -> list[Page]:
        try:
            with pymupdf.open(path) as document:  # type: ignore[no-untyped-call]
                raw_pages = [list(_read_lines(page)) for page in document]
        except RuntimeError as error:  # base of every PyMuPDF open/parse error
            raise DocumentLoadError(f"Cannot read PDF {path}: {error}") from error

        body = body_style(line for lines in raw_pages for line in lines)
        return [
            Page(
                source=path.name,
                number=number,
                text="\n".join(line.text for line in lines),
                prominent_lines=frozenset(
                    index for index, line in enumerate(lines) if is_prominent(line, body)
                ),
            )
            for number, lines in enumerate(without_running_lines(raw_pages), start=1)
            if lines
        ]


def _read_lines(page: Any) -> Iterator[LayoutLine]:
    height = page.rect.height
    content = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)
    for block in in_reading_order(content["blocks"]):
        for line in block.get("lines", []):
            spans = line["spans"]
            text = " ".join("".join(span["text"] for span in spans).split())
            if not text:
                continue
            main_span = max(spans, key=lambda span: len(span["text"].strip()))
            _, top, _, bottom = line["bbox"]
            yield LayoutLine(
                text=text,
                size=round(main_span["size"], 1),
                bold=bool(main_span["flags"] & pymupdf.TEXT_FONT_BOLD),
                in_margin=bottom < height * _MARGIN_RATIO or top > height * (1 - _MARGIN_RATIO),
            )
