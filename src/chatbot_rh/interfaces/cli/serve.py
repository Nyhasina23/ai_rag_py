"""`uv run serve`: open the chatbot in a web browser."""

import argparse

import uvicorn

from chatbot_rh.bootstrap import build_answer_question, build_document_viewer
from chatbot_rh.config import Settings
from chatbot_rh.interfaces.api.app import create_app
from chatbot_rh.interfaces.cli.runner import run


def main() -> None:
    argparse.ArgumentParser(description="Start the web interface.").parse_args()
    run(_serve)


def _serve(settings: Settings) -> None:
    app = create_app(
        build_answer_question(settings), build_document_viewer(settings), settings.hr_contact_email
    )
    print(f"Interface prête : http://{settings.server_host}:{settings.server_port}")
    uvicorn.run(app, host=settings.server_host, port=settings.server_port, log_level="warning")
