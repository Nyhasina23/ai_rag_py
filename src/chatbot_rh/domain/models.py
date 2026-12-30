"""Business entities shared by every layer. Pure data, no external dependency."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Page:
    """Text of one document page; the page number is what citations point to.
    `prominent_lines` holds the indexes of the lines that look like headings."""

    source: str
    number: int
    text: str
    prominent_lines: frozenset[int] = frozenset()


@dataclass(frozen=True, slots=True)
class Chunk:
    """A searchable passage. Never spans two pages, so its page is always exact."""

    id: str
    source: str
    page: int
    text: str
    section: str | None = None


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """A chunk returned by a search, with its similarity score (higher is closer)."""

    chunk: Chunk
    score: float


@dataclass(frozen=True, slots=True)
class Citation:
    """`number` is the passage number used in the answer text, e.g. [2]."""

    number: int
    source: str
    page: int
    section: str | None = None


@dataclass(frozen=True, slots=True)
class Answer:
    text: str
    citations: tuple[Citation, ...]
    is_refusal: bool = False


@dataclass(frozen=True, slots=True)
class Prompt:
    system: str
    user: str


@dataclass(frozen=True, slots=True)
class DocumentReport:
    """`sections` at 0 means no article was recognized: citations only give the page."""

    source: str
    pages: int
    chunks: int
    sections: int
