"""Chunking strategy: fixed-size character windows with overlap, one page at a time."""

from collections.abc import Sequence

from chatbot_rh.domain.models import Chunk, Page
from chatbot_rh.infrastructure.chunking.text_windows import TextWindows, chunk_id


class FixedSizeChunker:
    """Splits each page separately so every chunk keeps an exact page number."""

    def __init__(self, windows: TextWindows) -> None:
        self._windows = windows

    def split(self, pages: Sequence[Page]) -> list[Chunk]:
        return [
            Chunk(chunk_id(page.source, page.number, index), page.source, page.number, text)
            for page in pages
            for index, text in enumerate(self._windows.split(page.text))
        ]
