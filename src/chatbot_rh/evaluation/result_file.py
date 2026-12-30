"""Saves an evaluation run, so later versions of the chatbot can be compared with it."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import asdict
from pathlib import Path

from chatbot_rh.evaluation.report import QuestionResult, summarize


def save_results(
    path: Path, results: Sequence[QuestionResult], configuration: Mapping[str, str | int | float]
) -> None:
    content = {
        "configuration": dict(configuration),
        "summary": asdict(summarize(results)),
        "questions": [_to_dict(result) for result in results],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(content, ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8")


def _to_dict(result: QuestionResult) -> dict[str, object]:
    return {
        "id": result.question.id,
        "kind": result.question.kind,
        "rank": result.rank,
        "failures": result.failures,
        "answer": asdict(result.answer) if result.answer else None,
        "error": result.error,
    }
