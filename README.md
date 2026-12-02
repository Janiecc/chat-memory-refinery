# chat-memory-refinery

一个隐私优先、离线优先的参考工具，用来把聊天导出整理成**可审计、结构化的长期记忆候选**。

> 当前内置解析器支持官方 **ChatGPT** 对话 JSON / ZIP 导出。负责“读聊天、判断哪些内容值得成为长期记忆候选”的 **AI Agent / 提取器（Extractor Provider）**，以及存储端（Sink），都采用可替换接口。后续可以继续适配 Claude 等其他聊天平台、模型服务和记忆后端，但这些平台目前**尚未内置支持**。

[中文说明](#中文说明) · [English](#english)

## 中文说明

### 它能做什么

1. 解析 ChatGPT 导出中当前有效的对话分支。
2. 为每条候选保留稳定的来源引用。
3. 把来源任务交给可替换的 **AI Agent / 模型提取模块**，由它读取聊天内容并判断哪些信息值得形成长期记忆候选。
4. 校验原文证据片段和候选字段类型。
5. 输出 **tentative / pending-review** 状态的记忆候选。
6. 默认写入离线 JSONL，不直接连接远程记忆服务。

这个参考实现**不会把模型输出直接当成已确认事实**，默认不发起网络请求，也不会自动把候选写入长期记忆。

### 架构

```text
聊天导出
   ↓
本地解析器
   ↓
来源任务 + provenance
   ↓
可替换 AI Agent / 提取器
   ↓
证据校验后的候选
   ↓
MemorySink
   ├─ 本地 JSONL
   └─ 你自己的后端适配器
```

路由 / 分类策略同样是可替换的。当前公开基线只提供最小离线路径，之后可以再接入特定 Provider 或分类器。

### 快速开始

要求：Python 3.10+。运行时只使用 Python 标准库。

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

默认模式是 dry run：只统计来源任务，不写出候选。

使用 `--mock` 时，会调用确定性的本地 mock 提取器并导出待审核候选，全程不发起网络请求。

处理真实聊天导出时，请把输入文件和生成的 JSONL 放在 **Git 仓库之外**。默认 JSONL Sink 会拒绝把候选写进 Git checkout，并以 `0600` 权限创建新文件，也不会静默覆盖已有导出。

### 候选数据结构

Schema 位于：

`public_kit/schema/memory-candidate.schema.json`

候选会保留：

- 稳定的 `candidate_id`
- `title` 和 `body`
- 可选的 project / context / variant
- type 与 revision relation
- 原文中的精确 `evidence_quote`
- conversation / message / node 来源引用
- 可选 event time 与 confidence
- review status

所有提取器输出都会被强制设为：

```text
confirmation = tentative
status       = pending_review
```

Candidate ID 用来辅助幂等，不等同于语义去重：同一个稳定来源、同一份规范化候选输入会得到同一个 ID；同一条来源消息拆出的多个原子候选则会得到不同 ID。

### 可替换 AI Agent / 提取器

这里的“提取器”不是普通文本处理函数，而是记忆流水线里的 **AI Agent / 模型模块**：它读取一条聊天来源任务，判断其中是否存在值得长期保留的信息，并返回一个或多个结构化 Memory Candidate。之后再由本地校验层检查 evidence quote、字段类型和审核状态。

代码里的 `MemoryExtractorProvider` 就是这个 Agent 的统一接口。你可以自己实现它，也可以向 `OpenAICompatibleExtractor` 注入兼容 client；其他模型或 Agent 框架也可以通过适配器接入，而不用改候选数据契约和 Sink。

当前仓库只内置离线 `MockExtractorProvider` 作为演示，因此 clone 下来不会自动调用任何真实 AI。核心代码不携带 API 凭据、不默认选择任何付费 Provider，也不会因为一份配置文件就自动开启网络访问。生产环境应自行补充明确的网络授权、敏感数据处理、预算限制、重试与日志策略。

### 可替换存储端

`MemorySink` 定义：

```text
ensure_project(name)
create_memory(candidate)
update_memory(candidate)
```

`JsonlSink` 是默认离线实现。你可以把同一套接口映射到自己认证过的 API、数据库或其他记忆后端。

### 安全边界

ZIP 输入会限制：

- archive entry 数量
- 单个 export member 的解压后大小
- export 总 payload 大小
- 可疑压缩比

解析器不会把 ZIP 成员直接解压到磁盘。

以下情况会 fail closed：

- 来源 ID 冲突
- 候选字段类型非法
- 缺失或伪造 evidence quote
- 重复 candidate ID
- 同一 source ID 对应不同内容

这是一个紧凑的参考实现，不是完整生产级记忆系统。当前刻意不包含：

- 多模态导出解析
- Provider 预算记账
- 语义去重
- checkpoint / resume
- 生产级 routing policy

### 平台支持

- ChatGPT 导出解析：**已支持**
- Claude 等其他聊天平台：接口可扩展，**尚未内置实现**
- AI Agent / 提取器 Provider：可替换
- 记忆后端：可替换

### 来源与致谢

本仓库代码为独立实现。设计和导出格式层面的参考包括：

- [AI Chat Memory Migrator](https://github.com/douaru-chen2026/ai-chat-memory-migrator) — MIT
- [Serein](https://github.com/Yinglianchun/Serein) — MIT

详细来源说明见：

- `CODE_PROVENANCE.md`
- `THIRD_PARTY_NOTICES.md`

### License

MIT，见 `LICENSE`。

---

## English

A privacy-first, offline-first reference toolkit for turning chat exports into
**auditable, structured memory candidates**.

The current reference parser supports official **ChatGPT** conversation JSON/ZIP
exports. The **AI agent / extractor provider** — the component that reads chat
content and decides what is worth proposing as long-term memory — and the sink
are intentionally pluggable, so other chat exporters, model providers, agent
frameworks, and memory backends can be added without rewriting the core contract.

### What it does

1. Parses the active branch of a ChatGPT conversation export.
2. Keeps stable source references for every candidate task.
3. Passes source tasks to a replaceable **AI agent / model extractor** that decides which information is worth proposing as long-term memory.
4. Validates exact evidence quotations and candidate field types.
5. Emits **tentative / pending-review** memory candidates.
6. Writes to an offline JSONL sink by default.

The reference implementation does **not** treat model output as a verified fact,
does not make network requests by default, and does not auto-admit candidates
into long-term memory.

### Architecture

```text
chat export
   ↓
local parser
   ↓
source tasks + provenance
   ↓
replaceable AI agent / extractor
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

### Quick start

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

### Candidate contract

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

### Replaceable AI agent / extractor

The extractor is not just a text-processing helper. It is the **AI agent / model
component** in the memory pipeline: it reads one source task, decides whether the
message contains durable information worth keeping, and returns one or more
structured Memory Candidates. A local validation layer then checks evidence
quotes, field types, and review state.

`MemoryExtractorProvider` is the common interface for that agent. Implement it
directly, inject a compatible client into `OpenAICompatibleExtractor`, or add an
adapter for another model provider or agent framework without changing the
candidate contract or sink.

Only the offline `MockExtractorProvider` is bundled for demonstration, so a
fresh clone never calls a real AI service automatically. The core does not ship
API credentials, does not select a paid provider, and does not enable network
access by configuration alone. Production integrations should add their own
explicit authorization, sensitive-data handling, budget limits, retries, and
logging policy.

### Replaceable sink

`MemorySink` defines:

```text
ensure_project(name)
create_memory(candidate)
update_memory(candidate)
```

`JsonlSink` is the default offline implementation. A backend adapter can map
the same contract to an authenticated API or database.

### Safety boundaries

ZIP input is bounded by archive entry count, per-export-member uncompressed
size, total export payload size, and suspicious compression ratio. The parser
does not extract archive members to disk.

Malformed source IDs, invalid candidate fields, missing evidence quotations,
duplicate candidate IDs, and conflicting reused source IDs fail closed.

This is a compact reference implementation, not a complete production memory
system. It intentionally does not include multimodal export parsing, provider
budget accounting, semantic deduplication, checkpointing, or a production
routing policy.

### Platform support

- ChatGPT export parser: included
- Other chat platforms: adapter-friendly, but **not implemented yet**
- AI agent / extractor providers: pluggable
- Memory backends: pluggable

### Provenance and acknowledgements

The implementation is independently written. Design and export-format ideas were
informed by:

- [AI Chat Memory Migrator](https://github.com/douaru-chen2026/ai-chat-memory-migrator) — MIT
- [Serein](https://github.com/Yinglianchun/Serein) — MIT

See `CODE_PROVENANCE.md` and `THIRD_PARTY_NOTICES.md` for details.

### License

MIT. See `LICENSE`.
