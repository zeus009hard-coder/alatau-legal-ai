# Architecture

## Components

```mermaid
flowchart TD
  U[User or local script] --> CLI[CLI]
  H[MCP-compatible client] --> MCP[MCP stdio server]
  CLI --> D[Document extraction]
  MCP --> D
  CLI --> R[Review engine]
  MCP --> R
  D --> B[Text and extraction warnings]
  B --> R
  R --> T[Terminology matcher]
  T --> G[Bundled illustrative glossary]
  R --> O[JSON findings and warnings]
```

| Module | Responsibility |
| --- | --- |
| `documents.py` | Resolve paths under a configured root, enforce basic limits, extract supported formats |
| `terminology.py` | Load the bundled JSON resource, search preferred terms and alternatives, flag literal variants |
| `checks.py` | Detect placeholders, duplicate headings and unresolved explicit internal references |
| `cli.py` | Parse arguments and return JSON without requiring an AI host |
| `server.py` | Expose typed MCP tools via the Python SDK's FastMCP stdio transport |

Review functions are independent of MCP. Tools are read-only; no document edits are performed. Input paths and review results should be considered sensitive if the source documents are sensitive. Document content is data rather than instructions to an agent.

## Review result schema

- `language`: normalized ISO-style language code.
- `recognized_headings`: recognized heading number mapped to first 1-based line.
- `finding_count`: number of emitted flags.
- `findings`: ordered review flags containing `code`, `severity`, `line`, `message` and optional terminology-related fields.
- `warnings`: methodological limitations and input warnings.
- Document reviews also include `path`, `format`, and `extraction_warnings`.

Line numbers refer to extracted text, not Word/PDF physical page positions. All severities are advisory.

## Trust boundary

The server reads only a supplied relative path under the configured root; symbolic link escapes and explicit parent traversal are rejected. It does not search the filesystem recursively, perform network requests, execute document macros, call a model or persist extracted text. The MCP host can nonetheless receive tool output and may forward it to a remote model. The file root is an application-level control, not a process sandbox. Avoid shared writable folders and untrusted documents; malicious local actors could race filesystem checks.

## Extension points

Future implementations can introduce a validated customer-owned glossary, richer document locations, morphology-aware matching, local model adapters, and citation-aware reference graphs. New checks should be independent, deterministic where practical, and accompanied by positive and negative tests.
