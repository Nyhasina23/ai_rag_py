from chatbot_rh.application.answer_question import AnswerQuestion
from chatbot_rh.application.prompt_builder import PromptBuilder
from chatbot_rh.application.retrieve_passages import RetrievePassages
from chatbot_rh.domain.models import Chunk, Citation, RetrievedChunk
from tests.fakes import FakeEmbedder, FakeLLM, InMemoryVectorStore

NO_ANSWER = "Je ne sais pas."


def _passage(page: int, text: str = "Employees get 20 days of leave.") -> RetrievedChunk:
    return RetrievedChunk(Chunk(f"id-{page}-{text}", "policy.pdf", page, text), score=0.9)


def _use_case(store: InMemoryVectorStore, llm: FakeLLM, top_k: int = 3) -> AnswerQuestion:
    builder = PromptBuilder("Answer from the context only.", "$context\nQ: $question")
    return AnswerQuestion(RetrievePassages(FakeEmbedder(), store, top_k), llm, builder, NO_ANSWER)


def test_answers_from_retrieved_passages_and_cites_only_the_ones_used() -> None:
    store = InMemoryVectorStore([_passage(3), _passage(7, "Sick leave rules.")])
    llm = FakeLLM("20 days [1].")

    answer = _use_case(store, llm).execute("How many days of leave?")

    assert answer.text == "20 days [1]."
    assert answer.citations == (
        Citation(1, "policy.pdf", 3, excerpt="Employees get 20 days of leave."),
    )
    assert "Employees get 20 days of leave." in llm.prompts[0].user
    assert "How many days of leave?" in llm.prompts[0].user


def test_refusal_is_polite_and_has_no_citation() -> None:
    llm = FakeLLM("NO_ANSWER\nDésolé, contactez le service RH.")

    answer = _use_case(InMemoryVectorStore([_passage(1)]), llm).execute("question")

    assert answer.is_refusal
    assert answer.text == "Désolé, contactez le service RH."
    assert answer.citations == ()


def test_searches_with_configured_top_k() -> None:
    store = InMemoryVectorStore([_passage(1)])

    _use_case(store, FakeLLM("ok"), top_k=4).execute("question")

    assert store.searches[0][1] == 4


def test_says_it_does_not_know_without_calling_llm_when_nothing_is_found() -> None:
    llm = FakeLLM("should not be used")

    answer = _use_case(InMemoryVectorStore(), llm).execute("What is the capital of France?")

    assert answer.text == NO_ANSWER
    assert answer.citations == ()
    assert llm.prompts == []
