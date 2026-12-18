"""Ingestion pipeline: load heterogeneous sources into one clean corpus."""

from migration_assistant.ingest.pipeline import IngestReport, run_pipeline
from migration_assistant.ingest.quality import QualityIssue, check_corpus
from migration_assistant.ingest.settings import Settings
from migration_assistant.models import Corpus

__all__ = [
    "Corpus",
    "IngestReport",
    "QualityIssue",
    "Settings",
    "check_corpus",
    "run_pipeline",
]
