"""`uv run ingest`: index every PDF found in SOURCES_DIR."""

import argparse

from chatbot_rh.bootstrap import build_ingest_documents
from chatbot_rh.config import Settings
from chatbot_rh.domain.models import DocumentReport
from chatbot_rh.interfaces.cli.runner import run


def main() -> None:
    argparse.ArgumentParser(description="Index the PDF files of SOURCES_DIR.").parse_args()
    run(_ingest)


def _ingest(settings: Settings) -> None:
    paths = sorted(settings.sources_dir.glob("*.pdf"))
    if not paths:
        print(f"Aucun PDF trouvé dans {settings.sources_dir}.")
        return
    reports = build_ingest_documents(settings).execute(paths)
    for report in reports:
        print(_format(report))


def _format(report: DocumentReport) -> str:
    summary = f"{report.source} : {report.pages} pages, {report.chunks} passages"
    if not report.chunks:
        return f"{summary} (aucun texte : PDF scanné ?)"
    if not report.sections:
        return f"{summary} (aucun article reconnu : citations par page seulement)"
    return f"{summary}, {report.sections} articles ou sections"
