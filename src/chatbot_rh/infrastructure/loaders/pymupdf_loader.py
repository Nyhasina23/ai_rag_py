"""DocumentLoader adapter for PDF files, based on PyMuPDF."""

import re
from pathlib import Path

import pymupdf

from chatbot_rh.domain.errors import DocumentLoadError
from chatbot_rh.domain.models import Page

_WHITESPACE = re.compile(r"\s+")


class PyMuPdfLoader:
    def load(self, path: Path) -> list[Page]:
        try:
            with pymupdf.open(path) as document:  # type: ignore[no-untyped-call]
                raw_pages = [(page.number + 1, page.get_text()) for page in document]
        except RuntimeError as error:  # base of every PyMuPDF open/parse error
            raise DocumentLoadError(f"Cannot read PDF {path}: {error}") from error

        pages = (Page(path.name, number, _normalize(text)) for number, text in raw_pages)
        return [page for page in pages if page.text]


def _normalize(text: str) -> str:
    """Collapse layout whitespace (line breaks, columns) into single spaces."""
    return _WHITESPACE.sub(" ", text).strip()
