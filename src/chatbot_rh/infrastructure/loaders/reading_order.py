"""Restores the visual reading order: PDF files often store tables after the page text."""

from collections.abc import Iterable, Mapping
from typing import Any

_TOLERANCE = 2.0  # points: neighbouring blocks may overlap slightly


def in_reading_order(blocks: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Keep the order of the file, except that a block waits for every block above it in
    the same column. A plain sort by height would mix the columns of a page."""
    waiting = list(blocks)
    ordered = []
    while waiting:
        ready = (
            index
            for index, block in enumerate(waiting)
            if not any(_is_above(other["bbox"], block["bbox"]) for other in waiting)
        )
        ordered.append(waiting.pop(next(ready, 0)))
    return ordered


def _is_above(box: tuple[float, ...], other: tuple[float, ...]) -> bool:
    left, top, right, bottom = box
    other_left, other_top, other_right, _ = other
    shares_column = left < other_right and other_left < right
    return shares_column and top < other_top and bottom <= other_top + _TOLERANCE
