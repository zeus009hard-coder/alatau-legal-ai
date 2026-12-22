"""Exercise the actual MCP protocol over stdio in a subprocess."""
import os
import sys
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class MCPIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_tools(self):
        env = {**os.environ, "ALATAU_DOCUMENT_ROOT": str(EXAMPLES)}
        params = StdioServerParameters(command=sys.executable,
                                       args=["-m", "alatau_legal_ai.server"], env=env)
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = await session.list_tools()
                self.assertEqual({tool.name for tool in tools.tools},
                                 {"extract_document", "lookup_term", "analyze_text", "analyze_document"})
                for name, args, key in (
                    ("extract_document", {"path": "sample_en.txt"}, "text"),
                    ("lookup_term", {"query": "Digital Asset"}, "entries"),
                    ("analyze_text", {"text": "Article 1. Draft [TBD]"}, "findings"),
                    ("analyze_document", {"path": "sample_kk.txt", "language": "kk"}, "finding_count"),
                ):
                    with self.subTest(tool=name):
                        result = await session.call_tool(name, args)
                        self.assertFalse(result.isError, str(result))
                        self.assertIn(key, result.structuredContent)
                        if name == "analyze_document":
                            self.assertEqual(result.structuredContent["finding_count"], 5)
                result = await session.call_tool("extract_document", {"path": "../secret.txt"})
                self.assertTrue(result.isError)
