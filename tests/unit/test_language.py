import pytest

from chatbot_rh.evaluation.language import detect_language


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Quel est le délai chez Acme ?", "fr"),
        ("What is the dress code at Acme's offices?", "en"),
        ("Le responsable « Ethics & Compliance » est prévenu.", "fr"),
        ("You must log it in the registre des cadeaux.", "en"),
    ],
)
def test_detects_the_main_language(text: str, expected: str) -> None:
    assert detect_language(text) == expected
