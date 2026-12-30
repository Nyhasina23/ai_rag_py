"""Results of an evaluation run, and the rates computed from them."""

from collections.abc import Iterable
from dataclasses import dataclass

from chatbot_rh.evaluation.questions import Question


@dataclass(frozen=True, slots=True)
class AnswerCheck:
    text: str
    sources: tuple[str, ...]
    has_facts: bool
    has_expected_citation: bool
    is_refusal: bool
    is_same_language: bool


@dataclass(frozen=True, slots=True)
class QuestionResult:
    """`answer` is missing when the LLM was not called or when its call failed (`error`)."""

    question: Question
    rank: int | None
    answer: AnswerCheck | None = None
    error: str | None = None

    @property
    def failures(self) -> tuple[str, ...]:
        if self.error:
            return ("error",)
        failures = []
        if not self.question.expects_refusal and self.rank is None:
            failures.append("retrieval")
        if self.answer:
            failures += self._answer_failures(self.answer)
            if not self.answer.is_same_language:
                failures.append("language")
        return tuple(failures)

    def _answer_failures(self, answer: AnswerCheck) -> list[str]:
        if self.question.expects_refusal:
            return [] if answer.is_refusal else ["missing_refusal"]
        if answer.is_refusal:
            return ["wrong_refusal"]
        checks = {"answer": answer.has_facts, "citation": answer.has_expected_citation}
        return [name for name, passed in checks.items() if not passed]


@dataclass(frozen=True, slots=True)
class Rate:
    passed: int
    total: int


@dataclass(frozen=True, slots=True)
class Summary:
    """Failed LLM calls are left out of the answer rates and counted in `errors`."""

    retrieval: Rate
    mean_reciprocal_rank: float
    answer: Rate
    citation: Rate
    refusal: Rate
    wrong_refusals: Rate
    language: Rate
    errors: int


def summarize(results: Iterable[QuestionResult]) -> Summary:
    results = list(results)
    answerable = [r for r in results if not r.question.expects_refusal]
    answered = [r.answer for r in answerable if r.answer]
    refusals = [r.answer for r in results if r.question.expects_refusal and r.answer]
    reciprocal_ranks = [1 / r.rank if r.rank else 0.0 for r in answerable]
    return Summary(
        retrieval=_rate(r.rank is not None for r in answerable),
        mean_reciprocal_rank=round(sum(reciprocal_ranks) / max(len(reciprocal_ranks), 1), 3),
        answer=_rate(a.has_facts and not a.is_refusal for a in answered),
        citation=_rate(a.has_expected_citation for a in answered),
        refusal=_rate(a.is_refusal for a in refusals),
        wrong_refusals=_rate(a.is_refusal for a in answered),
        language=_rate(r.answer.is_same_language for r in results if r.answer),
        errors=sum(r.error is not None for r in results),
    )


def _rate(outcomes: Iterable[bool]) -> Rate:
    values = list(outcomes)
    return Rate(passed=sum(values), total=len(values))
