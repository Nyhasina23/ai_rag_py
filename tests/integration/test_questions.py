"""A wrong expected answer makes the score wrong: check the questions against the PDFs."""

from pathlib import Path

import pytest

from chatbot_rh.evaluation.questions import load_questions
from chatbot_rh.evaluation.scoring import contains_facts
from chatbot_rh.infrastructure.loaders.pymupdf_loader import PyMuPdfLoader

pytestmark = pytest.mark.integration

QUESTIONS = load_questions(Path("evaluation/questions.toml"))


def test_ids_are_unique() -> None:
    assert len({question.id for question in QUESTIONS}) == len(QUESTIONS)


def test_quotes_are_on_the_expected_page_and_reference_answers_contain_the_facts() -> None:
    answerable = [question for question in QUESTIONS if question.source]
    pages = {
        (source, page.number): " ".join(page.text.split())
        for source in {str(question.source) for question in answerable}
        for page in PyMuPdfLoader().load(Path("data/sources") / source)
    }

    for question in answerable:
        page = pages[str(question.source), question.locations[0].page]
        assert question.quote in page, question.id
        assert contains_facts(question, question.answer), question.id
