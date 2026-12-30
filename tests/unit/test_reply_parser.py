from chatbot_rh.application.reply_parser import parse_reply
from chatbot_rh.domain.models import Chunk, Citation, RetrievedChunk

PASSAGES = [
    RetrievedChunk(Chunk("1", "a.pdf", 2, "Article 1 : Leave\nFirst.", "Article 1 : Leave"), 0.9),
    RetrievedChunk(Chunk("2", "b.pdf", 5, "Second."), 0.8),
    RetrievedChunk(Chunk("3", "a.pdf", 7, "Third.", "Article 4 : Pay"), 0.7),
]


def test_maps_cited_numbers_to_document_article_and_page() -> None:
    answer = parse_reply("Pay [3]. Leave [1, 3].", PASSAGES, "none")

    assert answer.citations == (
        Citation(1, "a.pdf", 2, "Article 1 : Leave", "First."),
        Citation(3, "a.pdf", 7, "Article 4 : Pay", "Third."),
    )


def test_ignores_numbers_that_match_no_passage() -> None:
    assert parse_reply("Invented [9].", PASSAGES, "none").citations == ()


def test_bare_refusal_marker_uses_the_default_message() -> None:
    answer = parse_reply(" NO_ANSWER ", PASSAGES, "Contactez les RH.")

    assert answer.text == "Contactez les RH."
    assert answer.citations == ()
