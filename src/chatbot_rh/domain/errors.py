"""Business errors. Adapters translate library errors into these, so callers never
depend on a provider's exception types."""


class ChatbotError(Exception):
    """Base class for every error raised on purpose by the chatbot."""


class DocumentLoadError(ChatbotError):
    pass


class DocumentNotFoundError(ChatbotError):
    pass


class EmbeddingError(ChatbotError):
    pass


class VectorStoreError(ChatbotError):
    pass


class LLMError(ChatbotError):
    pass


class EvaluationError(ChatbotError):
    pass
