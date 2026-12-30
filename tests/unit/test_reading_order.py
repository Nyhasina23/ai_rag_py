from collections.abc import Mapping
from typing import Any

from chatbot_rh.infrastructure.loaders.reading_order import in_reading_order


def _block(name: str, left: float, top: float, right: float, bottom: float) -> Mapping[str, Any]:
    return {"name": name, "bbox": (left, top, right, bottom)}


def _names(*blocks: Mapping[str, Any]) -> list[str]:
    return [block["name"] for block in in_reading_order(blocks)]


def test_table_stored_last_returns_under_its_heading() -> None:
    assert _names(
        _block("article 3", 0, 10, 100, 20),
        _block("article 4", 0, 60, 100, 70),
        _block("cell 1", 5, 30, 45, 40),
        _block("cell 2", 55, 30, 95, 40),
    ) == ["article 3", "cell 1", "cell 2", "article 4"]


def test_columns_are_not_mixed() -> None:
    assert _names(
        _block("left 1", 0, 10, 45, 20),
        _block("left 2", 0, 30, 45, 40),
        _block("right 1", 55, 10, 100, 20),
        _block("right 2", 55, 30, 100, 40),
    ) == ["left 1", "left 2", "right 1", "right 2"]


def test_page_number_stored_first_does_not_push_text_above_a_short_heading() -> None:
    assert _names(
        _block("page number", 48, 90, 52, 95),
        _block("short heading", 0, 10, 30, 20),
        _block("wide paragraph", 0, 30, 100, 40),
    ) == ["short heading", "wide paragraph", "page number"]
