# Alatau Legal AI

A local-first Python toolkit for extracting and reviewing multilingual legal and regulatory texts through both a command-line interface and a Model Context Protocol (MCP) server.

**Status:** early-stage, functional prototype (v0.1.0). The project is independent and is not an official service of Alatau City Authority or a source of binding legal interpretation. All bundled examples and terminology are illustrative and synthetic. There are no claims about adoption or download statistics.

## Why this project?

Legal drafting often involves comparing terminology across English, Russian and Kazakh, identifying unresolved drafting placeholders and checking document structure. This toolkit offers small, deterministic components that can be reused with an MCP-compatible AI assistant or run independently without a language model.

## What works today

| Capability | Implementation |
| --- | --- |
| Document extraction | UTF-8 TXT and Markdown, DOCX body paragraphs/tables, text-based PDF |
| Terminology | Searchable EN / RU / KK illustrative glossary; literal variant detection |
| Structural review | Duplicate numbered headings, unresolved explicit internal references and placeholders |
| CLI | JSON output, useful for scripts and pipelines |
| MCP | Four typed tools over local stdio, tested with an actual MCP client |
| Privacy controls | Explicit file selection, scoped document root, path traversal checks and basic resource limits |

No external model APIs, databases, telemetry, OCR or autonomous legal decisions are included. A host AI client may transmit tool results to its provider; local execution does **not** guarantee that data stays on-device when using that client.

## Quick start

Required: Python 3.11 or newer and pip. The tested runtime is Python 3.12.16.

### Windows (PowerShell)

```powershell
git clone https://github.com/zeus009hard-coder/alatau-legal-ai.git
cd alatau-legal-ai
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m alatau_legal_ai --root examples review sample_en.txt
```

There is no need to activate the virtual environment or change PowerShell execution policy. Use a Python 3.11 environment instead if 3.12 is unavailable.

### Linux / macOS

```sh
git clone https://github.com/zeus009hard-coder/alatau-legal-ai.git
cd alatau-legal-ai
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m alatau_legal_ai --root examples review sample_en.txt
```

If working from a ZIP release, extract it and open the extracted project directory instead of cloning. Installing dependencies requires access to the package registry (or a local wheel cache).

## CLI reference

Once the environment is active, use the following commands (or replace `python` with the virtual environment's Python executable):

```sh
python -m alatau_legal_ai --root examples extract sample_en.txt
python -m alatau_legal_ai --root examples review sample_ru.txt --language ru
python -m alatau_legal_ai --root examples review sample_kk.txt --language kk
python -m alatau_legal_ai lookup "Цифрлық актив"
python -m alatau_legal_ai --root examples serve
```

The equivalent installed entry point is `alatau-legal-ai`. Language codes are `en`, `ru`, and `kk` (the alias `kz` is also accepted). Supply a language explicitly; this release does not auto-detect languages. Paths passed to extraction and review must be relative to the configured document root. Commands return exit code 0 on success (including review findings) and 2 for expected invalid inputs. Review is not a pass/fail legal compliance gate.

The fictional English sample intentionally contains five findings: two glossary variants, one unresolved internal reference, one placeholder, and one duplicate heading.

Example finding (abridged):

```json
{
  "code": "TERM_VARIANT",
  "severity": "review",
  "line": 7,
  "term_id": "governing_body",
  "observed": "Management Body",
  "suggested": "Governing Body"
}
```

## MCP integration

The server runs locally over stdio, not HTTP. It exposes:

| Tool | Arguments | Result |
| --- | --- | --- |
| `extract_document` | `path` | Extracted body text, format, warnings |
| `lookup_term` | `query`, optional `language` | Matching glossary entries and notice |
| `analyze_text` | `text`, optional `language` | Review findings and recognized headings |
| `analyze_document` | `path`, optional `language` | Review findings and extraction warnings |

### Example MCP client configuration (Windows)

For a desktop client accepting the common `mcpServers` JSON configuration, merge the following entry into its existing configuration. Replace the example paths with your own absolute paths; do not overwrite unrelated server entries.

```json
{
  "mcpServers": {
    "alatau-legal-ai": {
      "command": "C:/projects/alatau-legal-ai/.venv/Scripts/python.exe",
      "args": ["-m", "alatau_legal_ai.server"],
      "env": {
        "ALATAU_DOCUMENT_ROOT": "C:/projects/alatau-legal-ai/examples"
      }
    }
  }
}
```

Linux/macOS: use an absolute path ending in `.venv/bin/python` and the appropriate absolute document root. Restart the client when required. Client configuration interfaces vary; consult your installed client's MCP settings. This release's protocol was tested programmatically, not through a live Claude installation.

Try asking your MCP-capable assistant:

> Use the Alatau Legal AI analyze_document tool on sample_en.txt with language en. Summarize the review findings without treating them as legal conclusions.

For actual use, create a dedicated private folder containing **only** documents authorized for that particular client. Set `ALATAU_DOCUMENT_ROOT` to that folder. Do not use a whole home directory, shared drive or confidential work repository. In the absence of configuration the server uses its current working directory.

## Tests

```sh
python -m unittest discover -s tests -v
```

Tests cover local parsing, PDF extraction and missing-text warnings, DOCX tables, terminology, language handling, review heuristics, CLI errors, path traversal, symlink escape handling and the live MCP stdio handshake/tool calls. Tests generate documents in temporary directories. GitHub Actions configuration is provided for Linux and Windows on Python 3.11 and 3.12; hosted CI results are not claimed here.

## Limitations

- Findings are suggestions for human review, not advice about legal validity or compliance.
- The six-entry glossary demonstrates a schema and does not contain verified official translations. Exact phrase matching does not perform morphological analysis.
- Heading matching expects `Article N` / `Section N` (EN), `Статья N` (RU), or `N-бап` (KK). It does not parse hierarchical numbering. References require explicit supported wording such as “Article 9 of this Act”. Article and Section numbering share one namespace in this version.
- Only UTF-8 text and body DOCX paragraphs/tables are supported. Headers, footnotes, images, tracked changes, complex layout and OCR may be omitted. PDFs may extract out of order.
- Processing is limited to 10 MiB per file, 100 PDF pages, 200,000 extracted characters and basic DOCX archive limits. These are not a sandbox or a defense against every hostile file. Process only trusted documents.

See [Architecture](docs/architecture.md), [Contributing](CONTRIBUTING.md), [Security](SECURITY.md) and [Roadmap](ROADMAP.md).

## License

MIT. Third-party dependencies retain their respective licenses. No proprietary datasets or internal regulatory documents are bundled.
