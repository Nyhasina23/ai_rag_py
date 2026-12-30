"""Layout analysis of PDF pages: which lines stand out, which are running headers."""

import re
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

_LARGER_THAN_BODY = 1.05
_DIGITS = re.compile(r"\d+")
_MIN_PAGES_FOR_REPETITION = 3


@dataclass(frozen=True, slots=True)
class LayoutLine:
    text: str
    size: float
    bold: bool
    in_margin: bool


def body_style(lines: Iterable[LayoutLine]) -> tuple[float, bool]:
    """The (size, bold) pair covering the most characters: the document's running text."""
    weights: Counter[tuple[float, bool]] = Counter()
    for line in lines:
        weights[line.size, line.bold] += len(line.text)
    return weights.most_common(1)[0][0] if weights else (0.0, False)


def is_prominent(line: LayoutLine, body: tuple[float, bool]) -> bool:
    """Relative to the document itself, so no font size is hard-coded."""
    body_size, body_bold = body
    return line.size > body_size * _LARGER_THAN_BODY or (line.bold and not body_bold)


def without_running_lines(pages: Sequence[list[LayoutLine]]) -> list[list[LayoutLine]]:
    """Drop headers, footers and page numbers: margin lines found on most pages.
    Digits are ignored in the comparison because page numbers change."""
    if len(pages) < _MIN_PAGES_FOR_REPETITION:
        return list(pages)
    counts = Counter(
        pattern for lines in pages for pattern in {_pattern(x) for x in lines if x.in_margin}
    )
    running = {pattern for pattern, count in counts.items() if count * 2 > len(pages)}
    return [
        [line for line in lines if not (line.in_margin and _pattern(line) in running)]
        for lines in pages
    ]


def _pattern(line: LayoutLine) -> str:
    return _DIGITS.sub("#", line.text)
