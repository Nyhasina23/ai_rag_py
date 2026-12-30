"""Shared plumbing for CLI commands: logging, settings and user-facing error reporting."""

import logging
import sys
from collections.abc import Callable

from pydantic import ValidationError

from chatbot_rh.config import Settings
from chatbot_rh.domain.errors import ChatbotError


def run(command: Callable[[Settings], None]) -> None:
    """Run a command and turn expected failures into a clear message and exit code 1."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    logging.getLogger("chatbot_rh").setLevel(logging.INFO)
    try:
        command(Settings())  # type: ignore[call-arg]  # required fields come from .env
    except ValidationError as error:
        sys.exit(f"Configuration invalide (vérifie .env) :\n{error}")
    except ChatbotError as error:
        sys.exit(f"Erreur : {error}")
