"""JSON exchanged with the web page."""

from pydantic import BaseModel, ConfigDict, Field


class QuestionRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=2, max_length=500)
    sources: list[str] = Field(default_factory=list, max_length=1000)


class CitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    number: int
    source: str
    page: int
    section: str | None
    excerpt: str


class AnswerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    text: str
    is_refusal: bool
    citations: list[CitationResponse]


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    pages: int


class PageSettingsResponse(BaseModel):
    hr_contact_email: str
