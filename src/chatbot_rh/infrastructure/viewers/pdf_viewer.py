"""DocumentViewer adapter: shows the real PDF pages, with the cited passage highlighted."""

from collections.abc import Sequence
from pathlib import Path

import pymupdf

from chatbot_rh.domain.errors import DocumentNotFoundError
from chatbot_rh.domain.models import DocumentInfo, PageImage
from chatbot_rh.infrastructure.loaders.pdf_lines import PositionedLine, read_lines

_HIGHLIGHT_COLOR = (1.0, 0.9, 0.2)


class PdfViewer:
    def __init__(self, sources_dir: Path) -> None:
        self._sources_dir = sources_dir

    def list_documents(self) -> list[DocumentInfo]:
        documents = []
        for path in sorted(self._sources_dir.glob("*.pdf")):
            with pymupdf.open(path) as document:  # type: ignore[no-untyped-call]
                documents.append(DocumentInfo(path.name, document.page_count))
        return documents

    def render_page(self, source: str, number: int, width: int, highlight: str = "") -> PageImage:
        """The highlight is left out when the text is not found on the page."""
        with pymupdf.open(self._find(source)) as document:  # type: ignore[no-untyped-call]
            if not 1 <= number <= document.page_count:
                raise DocumentNotFoundError(f"{source} has no page {number}")
            page = document[number - 1]
            boxes = [line.box for line in _matching_lines(list(read_lines(page)), highlight)]
            if boxes:
                quads = [pymupdf.Rect(box).quad for box in boxes]  # type: ignore[no-untyped-call]
                annotation = page.add_highlight_annot(quads)
                annotation.set_colors(stroke=_HIGHLIGHT_COLOR)
                annotation.update()
            zoom = width / page.rect.width
            matrix = pymupdf.Matrix(zoom, zoom)  # type: ignore[no-untyped-call]
            top = min(box[1] for box in boxes) / page.rect.height if boxes else None
            return PageImage(page.get_pixmap(matrix=matrix).tobytes("png"), top)

    def _find(self, source: str) -> Path:
        """Only names listed in the folder are accepted, so no other file can be read."""
        for path in self._sources_dir.glob("*.pdf"):
            if path.name == source:
                return path
        raise DocumentNotFoundError(f"Unknown document: {source}")


def _matching_lines(lines: Sequence[PositionedLine], excerpt: str) -> list[PositionedLine]:
    """Find the excerpt in the page text, then keep the lines it covers."""
    excerpt = " ".join(excerpt.split())
    start = " ".join(line.layout.text for line in lines).find(excerpt)
    if not excerpt or start == -1:
        return []
    end = start + len(excerpt)
    matching = []
    position = 0
    for line in lines:
        line_end = position + len(line.layout.text)
        if position < end and line_end > start:
            matching.append(line)
        position = line_end + 1
    return matching
