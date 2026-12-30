"""Business entities shared by every layer. Pure data, no external dependency."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Page:
    """Text of one document page; the page number is what citations point to."""

    source: str
    number: int
    text: str


@dataclass(frozen=True, slots=True)
class Chunk:
    """A searchable passage. Never spans two pages, so its page is always exact."""

    id: str
    source: str
    page: int
    text: str


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """A chunk returned by a search, with its similarity score (higher is closer)."""

    chunk: Chunk
    score: float


@dataclass(frozen=True, slots=True)
class Citation:
    source: str
    page: int


@dataclass(frozen=True, slots=True)
class Answer:
    text: str
    citations: tuple[Citation, ...]


@dataclass(frozen=True, slots=True)
class Prompt:
    system: str
    user: str


@dataclass(frozen=True, slots=True)
class IngestionReport:
    documents: int
    pages: int
    chunks: int
