"""Synthetic/offline-first CLI: python3 -m public_kit."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .pipeline import iter_tasks, load_conversations, make_candidate
from .providers import MockExtractorProvider
from .sinks import JsonlSink


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Portable memory-candidate demo")
    parser.add_argument("--input", required=True, help="ChatGPT export JSON or ZIP")
    parser.add_argument("--output", help="new JSONL path OUTSIDE the repository")
    parser.add_argument("--config", default=None, help="local demo config")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true", help="count only (default)")
    modes.add_argument("--mock", action="store_true", help="create offline review candidates")
    args = parser.parse_args(argv)
    if args.mock and not args.output:
        parser.error("--mock requires --output")
    config: dict = {}
    if args.config:
        with Path(args.config).open("r", encoding="utf-8") as handle:
            config = json.load(handle)
        if not isinstance(config, dict) or config.get("network_enabled", False):
            parser.error("demo config must be an object with network_enabled=false")
    namespace = config.get("namespace", "personal")
    if not isinstance(namespace, str) or not namespace.strip():
        parser.error("namespace must be a nonempty string")
    try:
        tasks = list(iter_tasks(load_conversations(Path(args.input))))
        if not args.mock:
            print("dry-run: %d source tasks; no candidates exported; no network" % len(tasks))
            return 0
        provider = MockExtractorProvider()
        sink = JsonlSink(Path(args.output))
        for task in tasks:
            for entry in provider.extract(task).entries:
                sink.create_memory(make_candidate(task, entry, namespace=namespace))
        n = sink.commit()
        print("mock: %d pending-review candidates exported; no network" % n)
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        # Never log the source text or model response; only failure class.
        print("error: %s" % type(exc).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
