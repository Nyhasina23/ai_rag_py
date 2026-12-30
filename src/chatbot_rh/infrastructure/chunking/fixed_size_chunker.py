"""Chunking strategy: fixed-size character windows with overlap, one page at a time."""

import hashlib
from collections.abc import Iterator, Sequence

from chatbot_rh.domain.models import Chunk, Page


class FixedSizeChunker:
    """Splits each page separately so every chunk keeps an exact page number.
    Windows end on a space when possible, to avoid cutting words in half."""

    def __init__(self, chunk_size: int, chunk_overlap: int) -> None:
        if chunk_size <= 0 or not 0 <= chunk_overlap < chunk_size:
            raise ValueError("Expected chunk_size > 0 and 0 <= chunk_overlap < chunk_size")
        self._size = chunk_size
        self._overlap = chunk_overlap

    def split(self, pages: Sequence[Page]) -> list[Chunk]:
        return [
            Chunk(_chunk_id(page, index), page.source, page.number, text)
            for page in pages
            for index, text in enumerate(self._windows(page.text))
        ]

    def _windows(self, text: str) -> Iterator[str]:
        start = 0
        while start < len(text):
            end = self._window_end(text, start)
            window = text[start:end].strip()
            if window:
                yield window
            if end >= len(text):
                return
            start = max(end - self._overlap, start + 1)

    def _window_end(self, text: str, start: int) -> int:
        end = start + self._size
        if end >= len(text):
            return len(text)
        last_space = text.rfind(" ", start + self._overlap + 1, end)
        return last_space if last_space != -1 else end


def _chunk_id(page: Page, index: int) -> str:
    """Deterministic, so re-ingesting a document replaces its chunks instead of duplicating."""
    return hashlib.sha256(f"{page.source}|{page.number}|{index}".encode()).hexdigest()[:32]
