from chatbot_rh.infrastructure.loaders.page_layout import (
    LayoutLine,
    body_style,
    is_prominent,
    without_running_lines,
)


def _line(text: str, size: float = 11.0, bold: bool = False, margin: bool = False) -> LayoutLine:
    return LayoutLine(text, size, bold, margin)


def test_prominence_is_relative_to_the_body_text() -> None:
    title, bold, body = _line("Title", 12.0), _line("Bold", bold=True), _line("long body text " * 5)
    style = body_style([title, bold, body])

    assert [is_prominent(line, style) for line in (title, bold, body)] == [True, True, False]


def test_drops_headers_and_page_numbers_but_keeps_body_lines() -> None:
    pages = [
        [_line("Company", margin=True), _line(f"body {n}"), _line(str(n), margin=True)]
        for n in range(1, 5)
    ]

    assert [[x.text for x in page] for page in without_running_lines(pages)] == [
        [f"body {n}"] for n in range(1, 5)
    ]
