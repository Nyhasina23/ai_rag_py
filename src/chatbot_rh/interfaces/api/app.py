"""Web interface: a small JSON API and the page that uses it."""

import logging
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from chatbot_rh.application.answer_question import AnswerQuestion
from chatbot_rh.domain.errors import ChatbotError, DocumentNotFoundError
from chatbot_rh.domain.ports import DocumentViewer
from chatbot_rh.interfaces.api.schemas import AnswerResponse, DocumentResponse, QuestionRequest

logger = logging.getLogger(__name__)

_STATIC_DIR = Path(__file__).parent / "static"


def create_app(answer_question: AnswerQuestion, viewer: DocumentViewer) -> FastAPI:
    app = FastAPI(title="Chatbot RH")

    @app.get("/api/documents")
    def list_documents() -> list[DocumentResponse]:
        return [DocumentResponse.model_validate(d) for d in viewer.list_documents()]

    @app.post("/api/questions")
    def ask(request: QuestionRequest) -> AnswerResponse:
        return AnswerResponse.model_validate(answer_question.execute(request.question))

    @app.get("/api/documents/{source}/pages/{number}")
    def show_page(
        source: str,
        number: int,
        width: Annotated[int, Query(ge=100, le=2000)] = 1200,
        highlight: Annotated[str, Query(max_length=3000)] = "",
    ) -> Response:
        image = viewer.render_page(source, number, width, highlight)
        top = image.highlight_top
        headers = {} if top is None else {"X-Highlight-Top": f"{top:.3f}"}
        return Response(image.png, media_type="image/png", headers=headers)

    app.add_exception_handler(ChatbotError, _handle_error)
    app.mount("/", StaticFiles(directory=_STATIC_DIR, html=True))
    return app


def _handle_error(_: Request, error: Exception) -> JSONResponse:
    """Details stay in the logs: provider messages may reveal the configuration."""
    if isinstance(error, DocumentNotFoundError):
        return JSONResponse({"detail": "Page introuvable."}, status_code=404)
    logger.error("Request failed: %s", error)
    message = "Le service de réponse est indisponible pour le moment. Réessayez dans une minute."
    return JSONResponse({"detail": message}, status_code=502)
