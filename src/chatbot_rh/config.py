"""Application settings, read from environment variables and `.env`."""

from pathlib import Path
from typing import Literal, Self

from pydantic import Field, PositiveInt, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    llm_base_url: str
    llm_api_key: SecretStr
    llm_model: str
    llm_temperature: float = Field(default=0.0, ge=0.0, le=2.0)

    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_query_prefix: str = "query: "
    embedding_document_prefix: str = "passage: "

    chunking_strategy: Literal["article", "fixed"] = "article"
    chunk_size: PositiveInt = 700
    chunk_overlap: int = Field(default=100, ge=0)

    top_k: PositiveInt = 4
    sources_dir: Path = Path("data/sources")
    index_dir: Path = Path("data/index")
    collection_name: str = "company_policies"

    server_host: str = "127.0.0.1"
    server_port: int = Field(default=8000, ge=1, le=65535)
    hr_contact_email: str = ""

    evaluation_dir: Path = Path("evaluation")
    evaluation_delay_seconds: float = Field(default=3.0, ge=0.0)

    @model_validator(mode="after")
    def _overlap_smaller_than_chunk(self) -> Self:
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("CHUNK_OVERLAP must be smaller than CHUNK_SIZE")
        return self
