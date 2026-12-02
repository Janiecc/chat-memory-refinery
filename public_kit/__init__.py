"""Portable, offline-first contracts for auditable memory candidates."""
from .pipeline import iter_tasks, make_candidate, load_conversations
from .providers import ExtractionResult, MemoryExtractorProvider, MockExtractorProvider, OpenAICompatibleExtractor
from .sinks import MemorySink, JsonlSink

__all__ = [
    "iter_tasks", "make_candidate", "load_conversations",
    "ExtractionResult", "MemoryExtractorProvider", "MockExtractorProvider",
    "OpenAICompatibleExtractor", "MemorySink", "JsonlSink",
]
