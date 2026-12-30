"""`uv run evaluate`: measure the chatbot on the test questions."""

import argparse
from collections.abc import Sequence

from chatbot_rh.bootstrap import build_evaluate_chatbot
from chatbot_rh.config import Settings
from chatbot_rh.evaluation.questions import load_questions
from chatbot_rh.evaluation.report import QuestionResult, Rate, summarize
from chatbot_rh.evaluation.result_file import save_results
from chatbot_rh.interfaces.cli.runner import run

_FAILURES = {
    "retrieval": "bon passage non trouvé",
    "answer": "éléments attendus absents de la réponse",
    "citation": "mauvaise source citée",
    "wrong_refusal": "refus à tort",
    "missing_refusal": "refus attendu",
    "language": "mauvaise langue",
    "error": "appel au LLM en échec",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure the chatbot on the test questions.")
    parser.add_argument("--retrieval-only", action="store_true", help="no LLM call")
    parser.add_argument("--save", metavar="NAME", help="save the results under this name")
    arguments = parser.parse_args()
    run(lambda settings: _evaluate(settings, arguments.retrieval_only, arguments.save))


def _evaluate(settings: Settings, retrieval_only: bool, name: str | None) -> None:
    questions = load_questions(settings.evaluation_dir / "questions.toml")
    results = build_evaluate_chatbot(settings, retrieval_only).execute(questions)
    print(_format(results, settings.top_k, retrieval_only))
    if name:
        path = settings.evaluation_dir / "results" / f"{name}.json"
        save_results(path, results, _configuration(settings, retrieval_only))
        print(f"\nRésultats enregistrés dans {path}")


def _configuration(settings: Settings, retrieval_only: bool) -> dict[str, str | int | float]:
    fields = {"embedding_model", "chunking_strategy", "chunk_size", "chunk_overlap", "top_k"}
    if not retrieval_only:
        fields |= {"llm_model", "llm_temperature"}
    return settings.model_dump(include=fields)


def _format(results: Sequence[QuestionResult], top_k: int, retrieval_only: bool) -> str:
    summary = summarize(results)
    lines = [
        f"Recherche : {_percent(summary.retrieval)} (bon passage dans les {top_k} premiers)",
        f"Rang moyen réciproque : {summary.mean_reciprocal_rank:.2f} (1 = toujours en premier)",
    ]
    if not retrieval_only:
        lines += [
            f"Réponse   : {_percent(summary.answer)}",
            f"Citation  : {_percent(summary.citation)}",
            f"Refus     : {_percent(summary.refusal)} des questions hors document",
            f"Langue    : {_percent(summary.language)}",
            f"Refus à tort : {summary.wrong_refusals.passed}/{summary.wrong_refusals.total}",
        ]
    if summary.errors:
        lines.append(f"ATTENTION : {summary.errors} appel(s) en échec, score incomplet")
    failed = [result for result in results if result.failures]
    lines += ["", f"Questions ratées : {len(failed)}/{len(results)}"]
    lines += [
        f"  - {r.question.id} : {', '.join(_FAILURES[name] for name in r.failures)}" for r in failed
    ]
    return "\n".join(lines)


def _percent(rate: Rate) -> str:
    share = 100 * rate.passed / rate.total if rate.total else 0
    return f"{rate.passed}/{rate.total} ({share:.0f} %)"
