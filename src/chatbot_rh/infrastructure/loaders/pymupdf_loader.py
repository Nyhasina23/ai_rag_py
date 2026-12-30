"""DocumentLoader adapter for PDF files, based on PyMuPDF."""

from pathlib import Path

import pymupdf

from chatbot_rh.domain.errors import DocumentLoadError
from chatbot_rh.domain.models import Page
from chatbot_rh.infrastructure.loaders.page_layout import (
    body_style,
    is_prominent,
    without_running_lines,
)
from chatbot_rh.infrastructure.loaders.pdf_lines import read_lines


class PyMuPdfLoader:
    """Keeps line breaks and the lines that stand out: chunkers need them to find headings."""

    def load(self, path: Path) -> list[Page]:
        try:
            with pymupdf.open(path) as document:  # type: ignore[no-untyped-call]
                raw_pages = [[line.layout for line in read_lines(page)] for page in document]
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
