from pathlib import Path

import pytest

from chatbot_rh.application.answer_question import AnswerQuestion
from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.application.retrieve_passages import RetrievePassages
from chatbot_rh.domain.errors import EvaluationError, LLMError
from chatbot_rh.domain.models import Chunk, Prompt, RetrievedChunk
from chatbot_rh.domain.ports import LLMClient
from chatbot_rh.evaluation.evaluate_chatbot import EvaluateChatbot
from chatbot_rh.evaluation.questions import Location, Question, load_questions
from chatbot_rh.evaluation.report import QuestionResult, Rate, summarize
from tests.fakes import FakeEmbedder, FakeLLM, InMemoryVectorStore

LEAVE = Question(
    id="leave",
    kind="direct",
    question="How many days do we have?",
    source="a.pdf",
    locations=(Location(page=2, section="Article 1"),),
    facts=(("25",),),
    quote="25 days",
)
OFF_TOPIC = Question(id="off", kind="no_answer", question="What is the capital of Japan?")


class FailingLLM:
    def complete(self, prompt: Prompt) -> str:
        raise LLMError(f"quota ({len(prompt.user)})")


def _evaluate(
    llm: LLMClient | None, *questions: Question, text: str = "25 days"
) -> list[QuestionResult]:
    chunk = Chunk("1", "a.pdf", 2, text, "Article 1 : Leave")
    store = InMemoryVectorStore([RetrievedChunk(chunk, 0.9)])
    retrieve = RetrievePassages(FakeEmbedder(), store, top_k=4)
    builder = PromptBuilder("system", "$context $question")
    answer = AnswerQuestion(retrieve, llm, builder, "I do not have the answer.") if llm else None
    return EvaluateChatbot(retrieve, answer, 0.0, sleep=lambda _: None).execute(questions)


def test_good_answer_with_expected_source_has_no_failure() -> None:
    assert _evaluate(FakeLLM("You have 25 days [1]."), LEAVE)[0].failures == ()


def test_reports_each_kind_of_failure() -> None:
    assert _evaluate(FakeLLM("You have 30 days."), LEAVE)[0].failures == ("answer", "citation")
    assert _evaluate(FakeLLM("NO_ANSWER"), LEAVE)[0].failures == ("wrong_refusal",)
    assert _evaluate(FakeLLM("It is Tokyo [1]."), OFF_TOPIC)[0].failures == ("missing_refusal",)
    assert _evaluate(None, LEAVE, text="other")[0].failures == ("retrieval",)


def test_reports_an_answer_in_the_wrong_language() -> None:
    llm = FakeLLM("Vous avez 25 jours de congés dans l'année [1].")

    assert _evaluate(llm, LEAVE)[0].failures == ("language",)


def test_failed_llm_calls_are_reported_but_not_scored() -> None:
    summary = summarize(_evaluate(FailingLLM(), LEAVE, OFF_TOPIC))

    assert summary.errors == 2
    assert summary.retrieval == Rate(1, 1)
    assert summary.answer == summary.refusal == Rate(0, 0)


def test_summary_counts() -> None:
    summary = summarize(_evaluate(FakeLLM("NO_ANSWER"), LEAVE, OFF_TOPIC))

    assert summary.refusal == Rate(1, 1)
    assert summary.wrong_refusals == Rate(1, 1)
    assert summary.answer == Rate(0, 1)
    assert summary.mean_reciprocal_rank == 1.0


def test_incomplete_question_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "questions.toml"
    path.write_text('[[questions]]\nid = "x"\nkind = "direct"\nquestion = "?"\n')

    with pytest.raises(EvaluationError, match="required"):
        load_questions(path)
