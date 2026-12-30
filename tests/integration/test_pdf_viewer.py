from pathlib import Path

import pytest

from chatbot_rh.domain.errors import DocumentNotFoundError
from chatbot_rh.infrastructure.viewers.pdf_viewer import PdfViewer

pytestmark = pytest.mark.integration

VIEWER = PdfViewer(Path("data/sources"))
SAMPLE = "company_policies_sample.pdf"


def test_highlights_text_found_on_the_page_only() -> None:
    plain = VIEWER.render_page(SAMPLE, 7, 400)

    marked = VIEWER.render_page(SAMPLE, 7, 400, "no later than four (4) hours")

    assert plain.png.startswith(b"\x89PNG")
    assert plain.highlight_top is None
    assert marked.png != plain.png
    assert marked.highlight_top is not None and 0 < marked.highlight_top < 0.5
    assert VIEWER.render_page(SAMPLE, 7, 400, "text that is not there") == plain


@pytest.mark.parametrize(
    ("source", "page"), [(SAMPLE, 0), (SAMPLE, 99), ("../../pyproject.toml", 1), ("no.pdf", 1)]
)
def test_unknown_pages_and_files_are_refused(source: str, page: int) -> None:
    with pytest.raises(DocumentNotFoundError):
        VIEWER.render_page(source, page, 400)
