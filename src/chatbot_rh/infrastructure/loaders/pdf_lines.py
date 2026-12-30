"""Reads the text lines of a PDF page, in reading order, with their style and position."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any

import pymupdf

from chatbot_rh.infrastructure.loaders.page_layout import LayoutLine
from chatbot_rh.infrastructure.loaders.reading_order import in_reading_order

_MARGIN_RATIO = 0.1


@dataclass(frozen=True, slots=True)
class PositionedLine:
    layout: LayoutLine
    box: tuple[float, float, float, float]


def read_lines(page: Any) -> Iterator[PositionedLine]:
    height = page.rect.height
    content = page.get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)
    for block in in_reading_order(content["blocks"]):
        for line in block.get("lines", []):
            spans = line["spans"]
            text = " ".join("".join(span["text"] for span in spans).split())
            if not text:
                continue
            main_span = max(spans, key=lambda span: len(span["text"].strip()))
            _, top, _, bottom = line["bbox"]
            layout = LayoutLine(
                text=text,
                size=round(main_span["size"], 1),
                bold=bool(main_span["flags"] & pymupdf.TEXT_FONT_BOLD),
                in_margin=bottom < height * _MARGIN_RATIO or top > height * (1 - _MARGIN_RATIO),
            )
            yield PositionedLine(layout, line["bbox"])
