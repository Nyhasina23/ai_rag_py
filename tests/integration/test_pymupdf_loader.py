from pathlib import Path

import pytest

from chatbot_rh.domain.errors import DocumentLoadError
from chatbot_rh.infrastructure.loaders.pymupdf_loader import PyMuPdfLoader

pytestmark = pytest.mark.integration

SAMPLE_PDF = Path("data/sources/company_policies_sample.pdf")


@pytest.mark.skipif(not SAMPLE_PDF.exists(), reason="sample PDF not downloaded")
def test_loads_pages_with_one_based_numbers() -> None:
    pages = PyMuPdfLoader().load(SAMPLE_PDF)

    assert pages
    assert pages[0].number >= 1
    assert all(page.source == SAMPLE_PDF.name and page.text for page in pages)


def test_unreadable_file_raises_business_error(tmp_path: Path) -> None:
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf")

    with pytest.raises(DocumentLoadError):
        PyMuPdfLoader().load(broken)
