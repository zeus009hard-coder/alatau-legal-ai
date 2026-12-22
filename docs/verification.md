# Verification record — v0.1.0

Local verification used Python 3.12.16, MCP 1.29.0, python-docx 1.2.0 and pypdf 6.21.4.

- Editable Python package installation succeeded.
- Wheel build succeeded; the bundled JSON glossary was present in the wheel.
- `python -m unittest discover -s tests -v`: **23 tests passed**.
- MCP integration test initialized an actual stdio client session, listed all four tools, called each of them successfully and verified rejection of a traversal path.
- CLI review of the fictional English example produced all five expected review flags.
- CLI search returned the expected multilingual glossary entry.

The MCP SDK emitted an upstream Pydantic settings forward-reference warning in this environment; it did not prevent successful initialization or tool calls.

No live Claude Desktop session or hosted GitHub Actions run was tested. Windows/macOS and Python 3.11 have not been independently verified in this local run. No external repository was modified or published during archive creation.
