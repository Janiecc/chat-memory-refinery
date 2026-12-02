# Code provenance

This file records the provenance boundary for the public
`chat-memory-refinery` baseline.

## Independent implementation

The source code in this repository was independently written. No source code,
HTML, CSS, JavaScript bundles, database layer, web UI, CLI implementation, or
server implementation was copied from the projects listed below.

The implementation uses factual field names and structures present in official
ChatGPT exports, including `mapping`, `current_node`, `content.parts`, and
`conversations*.json`.

The official ChatGPT export viewer (`index.html`) was also used as a reference
for understanding the export data model, active-branch traversal, and related
format behavior. No JavaScript, CSS, HTML, bundled implementation code, or
embedded third-party code from that viewer was copied or redistributed. The
parser in this repository was independently implemented from the observed data
structures and design concepts.

## Design references

Two MIT-licensed projects informed design boundaries and interoperability ideas:

- **AI Chat Memory Migrator**  
  https://github.com/douaru-chen2026/ai-chat-memory-migrator  
  Reference ideas: text-cleaning/redaction boundaries, statistics, JSONL-style
  export, and attachment-list concepts. No parser, deduplication, web UI, or CLI
  source code was copied.

- **Serein**  
  https://github.com/Yinglianchun/Serein  
  Reference ideas: parsing ChatGPT `mapping` / `current_node`, stable
  conversation/message identity, reporting same-ID conflicts, and keeping
  import/deduplication boundaries auditable. No importer, database, server, web
  application, or business logic was copied.

## Runtime dependencies

The current baseline uses Python 3.10+ standard-library modules only. No
third-party Python package, vendored dependency, `node_modules`, or official
ChatGPT export viewer is included.

## Publication boundary

Only synthetic fixtures belong in this repository. Real chat exports,
credentials, generated candidate files, local paths, and private application
configuration must not be committed.

See `THIRD_PARTY_NOTICES.md` for reference-project license notices.
