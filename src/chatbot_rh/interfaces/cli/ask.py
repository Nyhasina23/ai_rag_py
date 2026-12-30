"""`uv run ask "question"`: answer a question from the indexed documents."""

import argparse

from chatbot_rh.bootstrap import build_answer_question
from chatbot_rh.config import Settings
from chatbot_rh.domain.models import Answer, Citation
from chatbot_rh.interfaces.cli.runner import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask a question about the indexed documents.")
    parser.add_argument("question", help="the question, in quotes")
    question: str = parser.parse_args().question
    run(lambda settings: _ask(settings, question))


def _ask(settings: Settings, question: str) -> None:
    answer = build_answer_question(settings).execute(question)
    print(_format(answer))


def _format(answer: Answer) -> str:
    if not answer.citations:
        return answer.text
    sources = "\n".join(f"  {_format_citation(citation)}" for citation in answer.citations)
    return f"{answer.text}\n\nSources :\n{sources}"


def _format_citation(citation: Citation) -> str:
    place = [citation.source, citation.section, f"page {citation.page}"]
    return f"[{citation.number}] " + ", ".join(part for part in place if part)
