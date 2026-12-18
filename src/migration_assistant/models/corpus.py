"""Normalized corpus: the single schema all sources merge into."""

from pydantic import BaseModel, Field

from migration_assistant.models.document import Document
from migration_assistant.models.ticket import Ticket


class Corpus(BaseModel):
    """The clean, validated collection Migration Assistant reasons over."""

    documents: list[Document] = Field(default_factory=list)
    tickets: list[Ticket] = Field(default_factory=list)
