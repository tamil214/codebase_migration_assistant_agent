"""Prompt construction for Migration Assistant LLM calls.

Prompts now live in the versioned ``migration_assistant.prompts`` library; this
module keeps the historical import path working.
"""

from migration_assistant.models import Ticket
from migration_assistant.prompts.ticket_summary import ticket_summary_prompt as _render


def ticket_summary_prompt(ticket: Ticket) -> str:
    """Build the prompt used to summarize a support ticket."""
    return _render(ticket)
