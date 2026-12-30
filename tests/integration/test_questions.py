"""A wrong expected answer makes the score wrong: check the questions against the PDFs."""

from pathlib import Path

import pytest

from chatbot_rh.evaluation.questions import load_questions
from chatbot_rh.evaluation.scoring import contains_facts, is_expected_place
from chatbot_rh.infrastructure.chunking.article_chunker import ArticleChunker
from chatbot_rh.infrastructure.chunking.fixed_size_chunker import FixedSizeChunker
from chatbot_rh.infrastructure.chunking.text_windows import TextWindows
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


def test_chunks_holding_the_quotes_are_attached_to_the_expected_article() -> None:
    windows = TextWindows(size=700, overlap=100)
    chunker = ArticleChunker(windows, FixedSizeChunker(windows))
    chunks = [
        chunk
        for source in {str(question.source) for question in QUESTIONS if question.source}
        for chunk in chunker.split(PyMuPdfLoader().load(Path("data/sources") / source))
    ]

    for question in (question for question in QUESTIONS if question.source):
        holders = [c for c in chunks if question.quote in " ".join(c.text.split())]
        assert any(is_expected_place(question, c.source, c.page, c.section) for c in holders), (
            question.id
        )
