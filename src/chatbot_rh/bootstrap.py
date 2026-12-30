"""Composition root: the only place that picks concrete adapters and wires the use cases.

Adding a provider means writing a new adapter and changing one factory below."""

from chatbot_rh.application.answer_question import AnswerQuestion
from chatbot_rh.application.ingest_documents import IngestDocuments
from chatbot_rh.application.prompt_builder import PromptBuilder, read_prompt
from chatbot_rh.application.retrieve_passages import RetrievePassages
from chatbot_rh.config import Settings
from chatbot_rh.domain.ports import (
    Chunker,
    DocumentLoader,
    DocumentViewer,
    Embedder,
    LLMClient,
    VectorStore,
)
from chatbot_rh.evaluation.evaluate_chatbot import EvaluateChatbot
from chatbot_rh.infrastructure.chunking.article_chunker import ArticleChunker
from chatbot_rh.infrastructure.chunking.fixed_size_chunker import FixedSizeChunker
from chatbot_rh.infrastructure.chunking.text_windows import TextWindows
from chatbot_rh.infrastructure.embeddings.sentence_transformer_embedder import (
    SentenceTransformerEmbedder,
)
from chatbot_rh.infrastructure.llm.openai_compatible_client import OpenAICompatibleClient
from chatbot_rh.infrastructure.loaders.pymupdf_loader import PyMuPdfLoader
from chatbot_rh.infrastructure.vector_stores.chroma_store import ChromaVectorStore
from chatbot_rh.infrastructure.viewers.pdf_viewer import PdfViewer


def build_ingest_documents(settings: Settings) -> IngestDocuments:
    return IngestDocuments(
        loader=_build_loader(),
        chunker=_build_chunker(settings),
        embedder=_build_embedder(settings),
        store=_build_vector_store(settings),
    )


def build_answer_question(settings: Settings) -> AnswerQuestion:
    return _build_answer_question(settings, _build_retrieve_passages(settings))


def build_document_viewer(settings: Settings) -> DocumentViewer:
    return PdfViewer(settings.sources_dir)


def build_evaluate_chatbot(settings: Settings, retrieval_only: bool) -> EvaluateChatbot:
    retrieve = _build_retrieve_passages(settings)
    answer = None if retrieval_only else _build_answer_question(settings, retrieve)
    return EvaluateChatbot(retrieve, answer, settings.evaluation_delay_seconds)


def _build_retrieve_passages(settings: Settings) -> RetrievePassages:
    return RetrievePassages(
        _build_embedder(settings), _build_vector_store(settings), settings.top_k
    )


def _build_answer_question(settings: Settings, retrieve: RetrievePassages) -> AnswerQuestion:
    return AnswerQuestion(
        retrieve=retrieve,
        llm=_build_llm(settings),
        prompt_builder=PromptBuilder.from_package(),
        no_answer_text=read_prompt("no_answer.txt"),
    )


def _build_loader() -> DocumentLoader:
    return PyMuPdfLoader()


def _build_chunker(settings: Settings) -> Chunker:
    windows = TextWindows(settings.chunk_size, settings.chunk_overlap)
    fixed_size = FixedSizeChunker(windows)
    if settings.chunking_strategy == "fixed":
        return fixed_size
    return ArticleChunker(windows, fallback=fixed_size)


def _build_embedder(settings: Settings) -> Embedder:
    return SentenceTransformerEmbedder(
        settings.embedding_model,
        query_prefix=settings.embedding_query_prefix,
        document_prefix=settings.embedding_document_prefix,
    )


def _build_vector_store(settings: Settings) -> VectorStore:
    settings.index_dir.mkdir(parents=True, exist_ok=True)
    return ChromaVectorStore(settings.index_dir, settings.collection_name)


def _build_llm(settings: Settings) -> LLMClient:
    return OpenAICompatibleClient(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key.get_secret_value(),
        model=settings.llm_model,
        temperature=settings.llm_temperature,
    )
