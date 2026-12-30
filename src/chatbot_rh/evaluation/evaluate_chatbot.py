"""Use case: run the test questions through the chatbot and check what comes back."""

import logging
import time
from collections.abc import Callable, Sequence

from chatbot_rh.application.answer_question import AnswerQuestion
from chatbot_rh.application.retrieve_passages import RetrievePassages
from chatbot_rh.domain.errors import LLMError
from chatbot_rh.domain.models import Answer
from chatbot_rh.evaluation.language import detect_language
from chatbot_rh.evaluation.questions import Question
from chatbot_rh.evaluation.report import AnswerCheck, QuestionResult
from chatbot_rh.evaluation.scoring import contains_facts, expected_rank, is_expected_place

logger = logging.getLogger(__name__)


class EvaluateChatbot:
    """Without `answer`, only the search is measured: free, fast and repeatable."""

    def __init__(
        self,
        retrieve: RetrievePassages,
        answer: AnswerQuestion | None,
        delay_seconds: float,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._retrieve = retrieve
        self._answer = answer
        self._delay_seconds = delay_seconds
        self._sleep = sleep

    def execute(self, questions: Sequence[Question]) -> list[QuestionResult]:
        results = []
        for index, question in enumerate(questions):
            if self._answer and index:
                self._sleep(self._delay_seconds)  # free LLM APIs limit requests per minute
            results.append(self._evaluate(question))
            logger.info("%d/%d %s", index + 1, len(questions), question.id)
        return results

    def _evaluate(self, question: Question) -> QuestionResult:
        rank = expected_rank(question, self._retrieve.execute(question.question))
        if self._answer is None:
            return QuestionResult(question, rank)
        try:
            answer = self._answer.execute(question.question)
        except LLMError as error:
            logger.warning("%s: %s", question.id, error)
            return QuestionResult(question, rank, error=str(error))
        return QuestionResult(question, rank, _check(question, answer))


def _check(question: Question, answer: Answer) -> AnswerCheck:
    return AnswerCheck(
        text=answer.text,
        sources=tuple(f"{c.source} | {c.section} | {c.page}" for c in answer.citations),
        has_facts=contains_facts(question, answer.text),
        has_expected_citation=any(
            is_expected_place(question, c.source, c.page, c.section) for c in answer.citations
        ),
        is_refusal=answer.is_refusal,
        is_same_language=detect_language(answer.text) == detect_language(question.question),
    )
