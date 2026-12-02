"""Minimal demonstration of export parsing and evidence-backed candidates.

This isolated example is NOT a substitute for a production pipeline's streaming
parser, classification, sensitive-content gates, checkpointing or model budgets.
It never sends data to a network and never infers long-term user facts itself.
"""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path
from typing import Any, Iterator


EXPORT_MEMBER = re.compile(r"^conversations(?:-\d+)?\.json$")
MAX_ZIP_ENTRIES = 10_000
MAX_ZIP_EXPORT_MEMBER_BYTES = 256 * 1024 * 1024
MAX_ZIP_EXPORT_TOTAL_BYTES = 512 * 1024 * 1024
MAX_ZIP_COMPRESSION_RATIO = 200.0
ZIP_RATIO_CHECK_MIN_BYTES = 1024 * 1024


def _bounded_export_members(archive: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    """Select root export JSON members while bounding archive resource use."""
    infos = archive.infolist()
    if len(infos) > MAX_ZIP_ENTRIES:
        raise ValueError("zip has too many entries")
    matches: list[zipfile.ZipInfo] = []
    total_size = 0
    for info in infos:
        if not EXPORT_MEMBER.fullmatch(info.filename):
            continue
        if info.flag_bits & 0x1:
            raise ValueError("encrypted export members are not supported")
        if info.file_size > MAX_ZIP_EXPORT_MEMBER_BYTES:
            raise ValueError("zip export member is too large")
        total_size += info.file_size
        if total_size > MAX_ZIP_EXPORT_TOTAL_BYTES:
            raise ValueError("zip export payload is too large")
        if info.file_size >= ZIP_RATIO_CHECK_MIN_BYTES:
            if info.compress_size <= 0:
                raise ValueError("zip export member has an invalid compression size")
            if info.file_size / info.compress_size > MAX_ZIP_COMPRESSION_RATIO:
                raise ValueError("zip export member has an unsafe compression ratio")
        matches.append(info)
    if not matches:
        raise ValueError("export has no conversations JSON files")
    return sorted(matches, key=lambda info: info.filename)


def load_conversations(path: Path) -> list[dict[str, Any]]:
    """Read ChatGPT conversation exports without extracting archive members."""
    path = Path(path)
    payloads: list[Any] = []
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            for info in _bounded_export_members(archive):
                with archive.open(info) as handle:
                    payloads.append(json.load(handle))
    elif path.suffix.lower() == ".json":
        with path.open("r", encoding="utf-8") as handle:
            payloads.append(json.load(handle))
    else:
        raise ValueError("expected .zip or .json export")
    records: list[dict[str, Any]] = []
    for payload in payloads:
        if not isinstance(payload, list):
            raise ValueError("conversations JSON must contain a list")
        if not all(isinstance(item, dict) for item in payload):
            raise ValueError("conversation rows must be objects")
        records.extend(payload)
    return records


def _text(message: dict[str, Any]) -> str:
    content = message.get("content") or {}
    if not isinstance(content, dict):
        return ""
    parts = content.get("parts") or []
    if not isinstance(parts, list):
        return ""
    return "\n".join(part for part in parts if isinstance(part, str)).strip()


def iter_tasks(conversations: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    """Follow current_node to preserve the active branch and source IDs."""
    seen_sources: dict[str, str] = {}
    for conversation in conversations:
        mapping = conversation.get("mapping") or {}
        if not isinstance(mapping, dict):
            continue
        conversation_id = str(conversation.get("id")
                              or conversation.get("conversation_id") or "")
        if not conversation_id:
            continue
        node_id = conversation.get("current_node")
        path: list[tuple[str, dict[str, Any]]] = []
        visited: set[str] = set()
        while isinstance(node_id, str) and node_id in mapping:
            if node_id in visited:
                raise ValueError("cyclic export mapping")
            visited.add(node_id)
            node = mapping[node_id]
            if not isinstance(node, dict):
                break
            path.append((node_id, node))
            node_id = node.get("parent")
        for source_id, node in reversed(path):
            message = node.get("message") or {}
            if not isinstance(message, dict):
                continue
            author = message.get("author") or {}
            if not isinstance(author, dict) or author.get("role") != "user":
                continue
            target = _text(message)
            if not target:
                continue
            message_id = str(message.get("id") or source_id)
            stable_source = conversation_id + "/" + message_id
            previous = seen_sources.get(stable_source)
            if previous is not None:
                if previous != target:
                    raise ValueError("conflicting messages share the same source ID")
                continue
            seen_sources[stable_source] = target
            stable_id = hashlib.sha256(stable_source.encode("utf-8")).hexdigest()[:24]
            yield {
                "task_id": stable_id,
                "text": target,
                "source_refs": [{
                    "conversation_id": conversation_id,
                    "message_id": message_id,
                    "node_id": source_id,
                }],
            }


def _optional_string(entry: dict[str, Any], name: str) -> str | None:
    value = entry.get(name)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string or null")
    value = value.strip()
    return value or None


def make_candidate(task: dict[str, Any], entry: dict[str, Any],
                   namespace: str = "personal") -> dict[str, Any]:
    """Validate one atomic candidate; never auto-promote it to confirmed."""
    quote = entry.get("evidence_quote")
    title = entry.get("title")
    body = entry.get("body")
    if not all(isinstance(v, str) and v.strip() for v in (quote, title, body)):
        raise ValueError("missing candidate title, body or evidence quote")
    if quote not in task["text"]:
        raise ValueError("evidence quote does not occur in the source")
    if not isinstance(namespace, str) or not namespace.strip():
        raise ValueError("namespace must be a nonempty string")
    namespace = namespace.strip()

    memory_type = entry.get("type", "statement")
    if not isinstance(memory_type, str) or not memory_type.strip():
        raise ValueError("type must be a nonempty string")
    memory_type = memory_type.strip()
    project = _optional_string(entry, "project")
    context = _optional_string(entry, "context")
    variant = _optional_string(entry, "variant")

    confidence = entry.get("confidence")
    if confidence is not None:
        if (isinstance(confidence, bool) or
                not isinstance(confidence, (float, int)) or
                not 0 <= confidence <= 1):
            raise ValueError("confidence must be between 0 and 1")
    revision = entry.get("revision_relation") or "none"
    if revision not in ("none", "supersedes", "amends", "superseded_by"):
        raise ValueError("invalid revision relation")
    event_time = entry.get("event_time")
    if event_time is not None and (
            not isinstance(event_time, str) or event_time not in task["text"]):
        event_time = None

    normalized = {
        "title": title.strip()[:160],
        "body": body.strip()[:4000],
        "project": project,
        "namespace": namespace,
        "type": memory_type,
        "context": context,
        "variant": variant,
        "revision_relation": revision,
        "event_time": event_time,
        "evidence_quote": quote,
    }
    identity = json.dumps(
        {"task_id": task["task_id"], **normalized},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    candidate_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]

    return {
        "candidate_id": candidate_id,
        **normalized,
        "confirmation": "tentative",
        "source_refs": task["source_refs"],
        "confidence": confidence,
        "status": "pending_review",
    }
