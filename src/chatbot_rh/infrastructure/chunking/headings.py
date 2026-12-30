"""Recognizes numbered headings ("Article 5 : …", "2.1 …") in French and English documents."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

_LEVELS = {
    "titre": 1, "title": 1, "partie": 1, "part": 1, "annexe": 1, "appendix": 1,
    "chapitre": 2, "chapter": 2,
    "section": 3,
    "article": 4, "art.": 4,
}  # fmt: skip
_KEYWORD = re.compile(
    rf"^(?P<keyword>(?i:{'|'.join(map(re.escape, _LEVELS))}))\s*"
    r"(?P<number>1er|(?i:premier)|\d+(?:[-.]\d+)*|[IVXLC]+|[A-Z])\b"
    r"\s*[:.)\-\u2013\u2014]*\s*(?P<title>.*)$"
)
_DECIMAL = re.compile(
    r"^(?P<number>\d{1,2}(?:\.\d{1,2})+|\d{1,2}(?=[.)]))[.)]?\s*(?P<title>[^\W\d_].*)$"
)
_DOT_LEADER = re.compile(r"\.{4,}|…{2,}")
_MAX_HEADING_LENGTH = 200
_MIN_TOC_ENTRIES = 5


@dataclass(frozen=True, slots=True)
class Heading:
    """`reference` is the short form ("Article 5") used to name the parents of a section."""

    level: int
    reference: str
    title: str
    is_keyword: bool

    @property
    def label(self) -> str:
        separator = " : " if self.is_keyword else " " if "." in self.reference else ". "
        return f"{self.reference}{separator}{self.title}" if self.title else self.reference


def parse_heading(line: str) -> Heading | None:
    """Match on wording only; the caller confirms with the layout of the line."""
    if len(line) > _MAX_HEADING_LENGTH:
        return None
    if match := _KEYWORD.match(line):
        keyword = match["keyword"].lower()
        name = "Article" if keyword == "art." else keyword.capitalize()
        reference = f"{name} {match['number']}"
        return Heading(_LEVELS[keyword], reference, match["title"].strip(), is_keyword=True)
    if match := _DECIMAL.match(line):
        level = match["number"].count(".") + 1
        return Heading(level, match["number"], match["title"].strip(), is_keyword=False)
    return None


def is_table_of_contents(lines: Sequence[str]) -> bool:
    """A contents page is mostly made of headings, which would hide the real ones."""
    words = [line for line in lines if any(char.isalpha() for char in line)]
    entries = sum(is_contents_entry(line) for line in words)
    return entries >= _MIN_TOC_ENTRIES and entries * 2 >= len(words)


def is_contents_entry(line: str) -> bool:
    return bool(_DOT_LEADER.search(line)) or parse_heading(line) is not None


def section_label(ancestors: Sequence[Heading]) -> str:
    """Name a section without ambiguity: article numbers may restart in each chapter,
    whereas a decimal number ("2.1") already contains its parents."""
    *parents, current = ancestors
    if not current.is_keyword:
        return current.label
    return ", ".join([*(parent.reference for parent in parents), current.label])
