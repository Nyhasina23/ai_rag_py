"""Building blocks shared by the chunking strategies."""

import hashlib
from collections.abc import Iterator


class TextWindows:
    """Cuts a text into overlapping windows that end on a space when possible,
    to avoid cutting words in half."""

    def __init__(self, size: int, overlap: int) -> None:
        if size <= 0 or not 0 <= overlap < size:
            raise ValueError("Expected chunk_size > 0 and 0 <= chunk_overlap < chunk_size")
        self._size = size
        self._overlap = overlap

    def split(self, text: str) -> Iterator[str]:
        """Layout whitespace is collapsed first: line breaks carry no meaning in a passage."""
        text = " ".join(text.split())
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


def chunk_id(source: str, page: int, index: int) -> str:
    """Deterministic, so re-ingesting an unchanged document gives the same ids."""
    return hashlib.sha256(f"{source}|{page}|{index}".encode()).hexdigest()[:32]
