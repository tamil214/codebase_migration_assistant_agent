"""Tests for the CB-04 migration domain report."""

from migration_assistant.domain import build_report
from migration_assistant.models import Corpus, Document, Ticket


def test_build_report_creates_migration_plan() -> None:
    corpus = Corpus(
        documents=[
            Document(
                id="D1",
                title="Legacy auth module",
                source_uri="file:///auth.md",
                content="Migrate auth; add tests.",
            ),
        ],
        tickets=[
            Ticket(
                id="T1",
                title="Coverage gap in payments",
                requester="qa@x.com",
                description="add pytest coverage",
            ),
            Ticket(
                id="T2",
                title="Rollback plan",
                requester="dba@x.com",
                description="database rollback risk",
            ),
        ],
    )
    report = build_report(corpus)
    assert report["product"] == "Codebase Migration Assistant"
    assert report["modules"]
    assert report["test_loop"]["ticket_count"] == 1
    assert report["risks"]
    assert report["plan"]
