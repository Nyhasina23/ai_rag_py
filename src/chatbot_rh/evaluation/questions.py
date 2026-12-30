"""Test questions, validated when read from `evaluation/questions.toml`."""

import tomllib
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from chatbot_rh.domain.errors import EvaluationError


class Location(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    page: int
    section: str | None = None


class Question(BaseModel):
    """`facts` lists groups of variants: the answer must contain one variant of each group."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    kind: Literal["direct", "reworded", "cross_language", "no_answer"]
    question: str
    source: str | None = None
    locations: tuple[Location, ...] = ()
    answer: str = ""
    facts: tuple[tuple[str, ...], ...] = ()
    quote: str = ""

    @property
    def expects_refusal(self) -> bool:
        return self.kind == "no_answer"

    @model_validator(mode="after")
    def _expectations_match_kind(self) -> Self:
        complete = bool(self.source and self.locations and self.facts and self.quote)
        if self.expects_refusal and (self.source or self.locations or self.facts):
            raise ValueError(f"{self.id}: a no_answer question cannot expect a source")
        if not self.expects_refusal and not complete:
            raise ValueError(f"{self.id}: source, locations, facts and quote are required")
        return self


class _QuestionFile(BaseModel):
    questions: tuple[Question, ...]


def load_questions(path: Path) -> tuple[Question, ...]:
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
        return _QuestionFile.model_validate(content).questions
    except (OSError, tomllib.TOMLDecodeError, ValidationError) as error:
        raise EvaluationError(f"Cannot read test questions {path}: {error}") from error
