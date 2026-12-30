import pytest
from fastapi.testclient import TestClient

from chatbot_rh.application.answer_question import AnswerQuestion
from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.application.retrieve_passages import RetrievePassages
from chatbot_rh.domain.errors import DocumentNotFoundError, LLMError
from chatbot_rh.domain.models import Chunk, DocumentInfo, PageImage, Prompt, RetrievedChunk
from chatbot_rh.domain.ports import LLMClient
from chatbot_rh.interfaces.api.app import create_app
from tests.fakes import FakeEmbedder, FakeLLM, InMemoryVectorStore


class FakeViewer:
    def list_documents(self) -> list[DocumentInfo]:
        return [DocumentInfo("a.pdf", 3)]

    def render_page(self, source: str, number: int, width: int, highlight: str = "") -> PageImage:
        if source != "a.pdf":
            raise DocumentNotFoundError(source)
        return PageImage(f"{number}|{width}|{highlight}".encode(), 0.25)


class FailingLLM:
    def complete(self, prompt: Prompt) -> str:
        raise LLMError(f"secret-model failed on {len(prompt.user)} characters")


def _client(llm: LLMClient) -> TestClient:
    chunk = Chunk("1", "a.pdf", 2, "Article 1 : Leave\n25 days", "Article 1 : Leave")
    store = InMemoryVectorStore([RetrievedChunk(chunk, 0.9)])
    retrieve = RetrievePassages(FakeEmbedder(), store, top_k=4)
    answer = AnswerQuestion(retrieve, llm, PromptBuilder("s", "$context $question"), "none")
    return TestClient(create_app(answer, FakeViewer()))


def test_answer_carries_what_the_page_needs_to_show_the_source() -> None:
    response = _client(FakeLLM("25 days [1].")).post("/api/questions", json={"question": "How?"})

    assert response.json() == {
        "text": "25 days [1].",
        "is_refusal": False,
        "citations": [
            {
                "number": 1,
                "source": "a.pdf",
                "page": 2,
                "section": "Article 1 : Leave",
                "excerpt": "25 days",
            }
        ],
    }


def test_provider_errors_are_not_exposed() -> None:
    response = _client(FailingLLM()).post("/api/questions", json={"question": "How?"})

    assert response.status_code == 502
    assert "secret-model" not in response.text


@pytest.mark.parametrize("question", ["", "   ", "x" * 501])
def test_rejects_empty_or_oversized_questions(question: str) -> None:
    response = _client(FakeLLM("ok")).post("/api/questions", json={"question": question})

    assert response.status_code == 422


def test_serves_documents_pages_and_the_web_page() -> None:
    client = _client(FakeLLM("ok"))

    assert client.get("/api/documents").json() == [{"name": "a.pdf", "pages": 3}]
    page = client.get("/api/documents/a.pdf/pages/2", params={"width": 300, "highlight": "é"})
    assert page.text == "2|300|é"
    assert page.headers["X-Highlight-Top"] == "0.250"
    assert client.get("/api/documents/other.pdf/pages/1").status_code == 404
    assert "<!doctype html>" in client.get("/").text.lower()
