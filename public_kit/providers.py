"""Pluggable extractor contract; adapters require explicit caller injection.

The offline mock is the only provider constructed by the demo CLI.
OpenAI-compatible clients can implement extract_json without coupling the core
to a specific service or credential.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class ExtractionResult:
    entries: list[dict[str, Any]]
    usage: dict[str, Any] = field(default_factory=dict)


class MemoryExtractorProvider(Protocol):
    def extract(self, task: dict[str, Any]) -> ExtractionResult:
        ...


class MockExtractorProvider:
    """Echo source text as an UNREVIEWED candidate, not an inferred fact."""

    def extract(self, task: dict[str, Any]) -> ExtractionResult:
        source = task["text"]
        if not source.strip():
            return ExtractionResult(entries=[])
        excerpt = source[:2000]
        return ExtractionResult(entries=[{
            "title": "Unreviewed source statement",
            "body": excerpt,
            "evidence_quote": excerpt,
            "type": "statement",
            "confidence": None,
            "revision_relation": "none",
        }])


class OpenAICompatibleClient(Protocol):
    def extract_json(self, system_prompt: str, user_prompt: str,
                     max_tokens: int = 1600) -> tuple[dict[str, Any], dict[str, Any]]:
        ...


SYSTEM_PROMPT = """Extract only atomic, durable memory candidates grounded in the
provided user message. Do not infer private attributes, motives, or identity.
Each entry needs title, body, evidence_quote (an exact substring of the
message), type, confidence and optional project/context/variant/revision_relation.
Do not call any entry confirmed; all results require human review.
Return JSON: {"entries": []} when no durable fact exists."""


class OpenAICompatibleExtractor:
    """Adapter for an injected client; constructing it alone makes no calls."""

    def __init__(self, client: OpenAICompatibleClient, max_tokens: int = 1600):
        self.client = client
        self.max_tokens = max_tokens

    def extract(self, task: dict[str, Any]) -> ExtractionResult:
        response, usage = self.client.extract_json(
            SYSTEM_PROMPT, task["text"], max_tokens=self.max_tokens)
        entries = response.get("entries") if isinstance(response, dict) else None
        if not isinstance(entries, list) or not all(
                isinstance(row, dict) for row in entries):
            raise ValueError("provider returned invalid entries")
        return ExtractionResult(entries=entries, usage=usage)
