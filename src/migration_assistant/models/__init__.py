"""Typed domain models for Migration Assistant."""

from migration_assistant.models.agent_run import AgentRun, AgentRunStatus
from migration_assistant.models.answer import Answer
from migration_assistant.models.corpus import Corpus
from migration_assistant.models.document import Document
from migration_assistant.models.ticket import Ticket, TicketPriority, TicketStatus

__all__ = [
    "AgentRun",
    "AgentRunStatus",
    "Answer",
    "Corpus",
    "Document",
    "Ticket",
    "TicketPriority",
    "TicketStatus",
]
