# Third-party notices

The implementation in this repository is independently written. The projects
and official export artifacts below are acknowledged as design / data-format
references; their source code is not redistributed as part of this repository.

---

## 1. AI Chat Memory Migrator

- Repository: https://github.com/douaru-chen2026/ai-chat-memory-migrator
- License: MIT
- Referenced ideas: text-cleaning/redaction boundaries, statistics reports,
  JSONL-style export, and attachment-list concepts.

```text
MIT License

Copyright (c) 2026 douaru-chen2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 2. Serein

- Repository: https://github.com/Yinglianchun/Serein
- License: MIT
- Referenced ideas: ChatGPT `mapping` / `current_node` parsing concepts,
  stable conversation/message identity, same-ID conflict reporting, and
  auditable import/deduplication boundaries.

```text
MIT License

Copyright (c) 2026 ChiYouyu

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 3. Official ChatGPT export viewer (`index.html`)

The official ChatGPT export package's `index.html` was used as a reference for
understanding the export data model, active-branch traversal, and related format
behavior, including structures such as `conversations*.json`, `mapping`,
`current_node`, `content_type`, and `parts`.

No JavaScript, CSS, HTML, bundled implementation code, or embedded third-party
code from the official export viewer is copied, included, or redistributed in
this repository. The parser here is independently implemented from those
observed structures and design concepts.

---

## 4. Python standard library

The current baseline uses Python 3.10+ standard-library modules only and bundles
no third-party Python runtime package.
