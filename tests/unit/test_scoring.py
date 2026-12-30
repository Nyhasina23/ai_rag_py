import pytest

from chatbot_rh.domain.models import Chunk, RetrievedChunk
from chatbot_rh.evaluation.questions import Location, Question
from chatbot_rh.evaluation.scoring import contains_facts, expected_rank, is_expected_place


def _question(*facts: tuple[str, ...], section: str | None = "Article 1") -> Question:
    return Question(
        id="q",
        kind="direct",
        question="?",
        source="a.pdf",
        locations=(Location(page=2, section=section),),
        facts=facts or (("x",),),
        quote="x",
    )


@pytest.mark.parametrize(
    ("section", "expected"),
    [
        ("Article 1 : Leave", True),
        ("Chapitre 2, Article 1 : Leave", True),
        ("Article 15 : Pay", False),
        ("Article 1-2 : Pay", False),
        (None, False),
    ],
)
def test_article_must_match_exactly(section: str | None, expected: bool) -> None:
    assert is_expected_place(_question(), "a.pdf", 2, section) is expected


def test_decimal_section_is_not_confused_with_its_children() -> None:
    question = _question(section="4")

    assert is_expected_place(question, "a.pdf", 2, "4. Gifts")
    assert not is_expected_place(question, "a.pdf", 2, "4.2 Thresholds")


def test_page_alone_is_enough_without_numbered_articles() -> None:
    question = _question(section=None)

    assert is_expected_place(question, "a.pdf", 2, None)
    assert not is_expected_place(question, "a.pdf", 3, None)
    assert not is_expected_place(question, "b.pdf", 2, None)


def test_expected_rank_requires_the_exact_passage() -> None:
    other_part = RetrievedChunk(Chunk("1", "a.pdf", 2, "other", "Article 1 : A"), 0.9)
    other_source = RetrievedChunk(Chunk("2", "b.pdf", 2, "x", "Article 1 : A"), 0.9)
    right = RetrievedChunk(Chunk("3", "a.pdf", 2, "the\nx", "Article 1 : A"), 0.8)

    assert expected_rank(_question(), [other_part, other_source, right]) == 3
    assert expected_rank(_question(), [other_part, other_source]) is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Vous avez 5 jours.", True),
        ("Cinq jours.", True),
        ("Vous avez 15 jours.", False),
        ("Vous avez des jours [5].", False),
    ],
)
def test_facts_are_whole_words_outside_citation_marks(text: str, expected: bool) -> None:
    assert contains_facts(_question(("5", "cinq")), text) is expected


def test_every_group_is_required_and_star_accepts_any_ending() -> None:
    question = _question(("refus*",), ("1 000",))

    assert contains_facts(question, "Refusez au-delà de 1\u202f000 euros.")
    assert not contains_facts(question, "Refusez toujours.")
