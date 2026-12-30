"""LLMClient adapter for any OpenAI-compatible chat API (Groq, Gemini, OpenAI...)."""

import openai

from chatbot_rh.domain.errors import LLMError
from chatbot_rh.domain.models import Prompt


class OpenAICompatibleClient:
    """Switching provider only means changing base URL, key and model in `.env`."""

    def __init__(self, base_url: str, api_key: str, model: str, temperature: float) -> None:
        self._client = openai.OpenAI(base_url=base_url, api_key=api_key)
        self._model = model
        self._temperature = temperature

    def complete(self, prompt: Prompt) -> str:
        try:
            response = self._client.chat.completions.create(
                model=self._model,
                temperature=self._temperature,
                messages=[
                    {"role": "system", "content": prompt.system},
                    {"role": "user", "content": prompt.user},
                ],
            )
        except openai.OpenAIError as error:
            raise LLMError(f"LLM call failed ({self._model}): {error}") from error

        content = response.choices[0].message.content if response.choices else None
        if not content:
            raise LLMError(f"LLM returned an empty answer ({self._model})")
        return content
