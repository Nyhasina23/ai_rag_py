from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.domain.models import Chunk, RetrievedChunk


def test_numbers_passages_with_source_and_page() -> None:
    builder = PromptBuilder("system", "$context\n---\n$question")
    passages = [
        RetrievedChunk(Chunk("1", "a.pdf", 2, "First."), 0.9),
        RetrievedChunk(Chunk("2", "b.pdf", 5, "Second."), 0.8),
    ]

    prompt = builder.build("  Why {braces}?  ", passages)

    assert prompt.system == "system"
    assert prompt.user == (
        "[1] (source: a.pdf, page 2)\nFirst.\n\n"
        "[2] (source: b.pdf, page 5)\nSecond.\n---\nWhy {braces}?"
    )


def test_packaged_templates_enforce_grounding_and_citations() -> None:
    builder = PromptBuilder.from_package()

    prompt = builder.build("question", [RetrievedChunk(Chunk("1", "a.pdf", 1, "text"), 1.0)])

    assert "ONLY" in prompt.system
    assert "Je ne sais pas" in prompt.system
    assert "page" in prompt.system
    assert "question" in prompt.user
