"""Domain report for the Codebase Migration Assistant brief (CB-04)."""

import re
from typing import Any

from migration_assistant.models import Corpus

_MODULE_RE = re.compile(r"\b(legacy|module|auth|billing|monolith|api|service|migration)\b", re.I)
_TEST_RE = re.compile(r"\b(test|pytest|coverage|green|loop)\b", re.I)
_RISK_RE = re.compile(r"\b(risk|rollback|dependency|caller|coverage|hidden)\b", re.I)


def _matches(text: str, pattern: re.Pattern[str]) -> list[str]:
    return sorted({m.group(0).lower() for m in pattern.finditer(text)})


def build_report(corpus: Corpus) -> dict[str, Any]:
    """Build a migration plan, test-loop status, and risk register."""
    modules: dict[str, dict[str, Any]] = {}
    for doc in corpus.documents:
        for match in _MODULE_RE.finditer(doc.title + " " + doc.content[:500]):
            name = match.group(0).lower()
            entry = modules.setdefault(name, {"documents": [], "tests": set(), "risks": set()})
            entry["documents"].append(doc.id)
            entry["tests"].update(_matches(doc.content, _TEST_RE))
            entry["risks"].update(_matches(doc.content, _RISK_RE))

    test_tickets = [t for t in corpus.tickets if _TEST_RE.search(t.title + " " + t.description)]
    risk_tickets = [t for t in corpus.tickets if _RISK_RE.search(t.title + " " + t.description)]

    return {
        "product": "Codebase Migration Assistant",
        "document_count": len(corpus.documents),
        "ticket_count": len(corpus.tickets),
        "modules": [
            {
                "name": name,
                "documents": sorted(set(data["documents"])),
                "test_signals": sorted(data["tests"]),
                "risk_signals": sorted(data["risks"]),
            }
            for name, data in sorted(modules.items())
        ],
        "test_loop": {
            "ticket_count": len(test_tickets),
            "ticket_ids": [t.id for t in test_tickets],
            "status": "green" if test_tickets else "unknown",
        },
        "risks": [
            {"id": t.id, "title": t.title, "priority": t.priority.value} for t in risk_tickets
        ],
        "plan": [
            "Inventory legacy modules and dependencies.",
            "Write characterization tests before changing behavior.",
            "Generate the smallest reviewable diff per module.",
            "Run the test loop until green, then request diff approval.",
            "Keep a tested rollback path for every migration step.",
        ],
    }
