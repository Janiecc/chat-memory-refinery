# chat-memory-refinery

A privacy-first, offline-first reference toolkit for turning chat exports into
**auditable, structured memory candidates**.

> 中文：一个隐私优先的聊天记忆提炼工具，把聊天导出转换为可审计、结构化的长期记忆候选。

The current reference parser supports official **ChatGPT** conversation JSON/ZIP
exports. The provider and sink boundaries are intentionally pluggable so other
chat exporters, extractors, and memory backends can be added without rewriting
the core contract.

## What it does

1. Parses the active branch of a ChatGPT conversation export.
2. Keeps stable source references for every candidate task.
3. Passes tasks through a replaceable extractor interface.
4. Validates exact evidence quotations and candidate field types.
5. Emits **tentative / pending-review** memory candidates.
6. Writes to an offline JSONL sink by default.

The reference implementation does **not** treat model output as a verified fact,
does not make network requests by default, and does not auto-admit candidates
into long-term memory.

## Architecture

```text
chat export
   ↓
local parser
   ↓
source tasks + provenance
   ↓
replaceable extractor
   ↓
evidence-checked candidates
   ↓
MemorySink
   ├─ local JSONL
   └─ your own backend adapter
```

Routing/classification policy is intentionally replaceable. The public baseline
ships only the minimal offline path; provider-specific routing can be layered on
later.

## Quick start

Requirements: Python 3.10+. Runtime dependencies: Python standard library only.

```bash
python3 -m unittest discover -s tests -p "test_public_kit.py"

python3 -m public_kit \
  --input public_kit/examples/synthetic-export.json

python3 -m public_kit \
  --input public_kit/examples/synthetic-export.json \
  --config public_kit/config.example.json \
  --mock \
  --output /tmp/memory-candidates-example.jsonl
```

Default mode is a dry run: it counts source tasks and writes nothing.
`--mock` uses a deterministic local echo extractor and exports review
candidates. No network request occurs.

For real exports, keep input files and generated JSONL **outside Git
repositories**. The JSONL sink refuses output paths inside a Git checkout,
creates files with mode `0600`, and never silently overwrites an existing
export.

## Candidate contract

See `public_kit/schema/memory-candidate.schema.json`.

Candidates preserve stable candidate identity, source references, exact evidence
quotes, project/namespace metadata, type, optional context/variant/event time,
revision relation, confidence, and review status.

All extractor output is forced to:

```text
confirmation = tentative
status       = pending_review
```

Candidate IDs are an idempotency aid, not semantic deduplication: identical
normalized candidate input from the same stable source reproduces the same ID,
while multiple atomic candidates from one source receive distinct IDs.

## Replaceable extractor

Implement the `MemoryExtractorProvider` contract, or inject a client compatible
with `OpenAICompatibleExtractor`.

The core does not ship API credentials, does not select a paid provider, and
does not enable network access by configuration alone. Production integrations
should add their own explicit authorization, sensitive-data handling, budget
limits, retries, and logging policy.

## Replaceable sink

`MemorySink` defines:

```text
ensure_project(name)
create_memory(candidate)
update_memory(candidate)
```

`JsonlSink` is the default offline implementation. A backend adapter can map
the same contract to an authenticated API or database.

## Safety boundaries

ZIP input is bounded by archive entry count, per-export-member uncompressed
size, total export payload size, and suspicious compression ratio. The parser
does not extract archive members to disk.

Malformed source IDs, invalid candidate fields, missing evidence quotations,
duplicate candidate IDs, and conflicting reused source IDs fail closed.

This is a compact reference implementation, not a complete production memory
system. It intentionally does not include multimodal export parsing, provider
budget accounting, semantic deduplication, checkpointing, or a production
routing policy.

## Platform support

- ChatGPT export parser: included
- Other chat platforms: adapter-friendly, but **not implemented yet**
- Extractor providers: pluggable
- Memory backends: pluggable

## Provenance and acknowledgements

The implementation is independently written. Design and export-format ideas were
informed by:

- [AI Chat Memory Migrator](https://github.com/douaru-chen2026/ai-chat-memory-migrator) — MIT
- [Serein](https://github.com/Yinglianchun/Serein) — MIT

See `CODE_PROVENANCE.md` and `THIRD_PARTY_NOTICES.md` for details.

## License

MIT. See `LICENSE`.
