---
title: MCP servers for parsing PDFs compared, Docling MCP, MarkItDown MCP, pdf-mcp and ReadAnyDoc
description: Which MCP server to use for parsing PDFs in Claude, Cursor and other assistants. Docling MCP, MarkItDown MCP, pdf-mcp, LlamaCloud MCP and ReadAnyDoc compared on scans, tables, citations, licence and cost, with the install line for each.
---

# MCP servers for parsing PDFs

**Most PDF MCP servers hand your assistant text. Only one hands it proof.**
ReadAnyDoc's MCP server returns most extracted values with the page, the box and a confidence, so the assistant can
show where an answer came from. The others convert the file to Markdown or JSON and stop there.

That matters for invoices, contracts and filings. For "read this PDF and summarise it", the free local servers below
are enough and cost nothing per page. Last checked: 1 December 2026, from each project's own README.

## At a glance

| Server | By | Licence | Tools | Scanned PDFs | Citations per value | Cost per page | Runs |
|---|---|---|---|---|---|---|---|
| **ReadAnyDoc** | Unmute | Apache-2.0 | `parse_document`, `extract_fields` | yes, read by a vision model | yes: text, page box, confidence | about $0.003-0.005 to your model provider | local server, pages go to your model account |
| [Docling MCP](https://github.com/docling-project/docling-mcp) | Docling project (IBM) | MIT | convert documents to a structured Docling document, generate documents | yes, local OCR engines | no (element positions) | free | fully local |
| [MarkItDown MCP](https://github.com/microsoft/markitdown) | Microsoft | MIT | `convert_to_markdown(uri)` | only with the `markitdown-ocr` plugin and an LLM client, or Azure Document Intelligence | no | free without OCR | fully local |
| [pdf-mcp](https://github.com/jztan/pdf-mcp) | jztan | MIT | search and question answering over one PDF or a folder, with page-level evidence | see its README | page-level | free | local |
| [LlamaCloud MCP](https://github.com/run-llama/mcp-server-llamacloud) | LlamaIndex | MIT | query managed indexes on LlamaCloud | parsed by LlamaParse in the cloud | from the index | LlamaCloud credits | cloud |

## Pick by what you are doing

- **"Summarise this PDF" on clean digital files, free and offline**: MarkItDown MCP (one tool, tiny) or Docling MCP
  (better layout and tables).
- **Scans, photos, handwriting, dense tables**: ReadAnyDoc (a vision model reads the page; 85.4 on olmOCR-bench,
  measured) or Docling MCP if nothing may leave the machine.
- **"Pull these fields out and show me where each one is"**: ReadAnyDoc. `extract_fields` takes a JSON Schema and
  returns the values, most with a citation, and a warning when something was not found.
- **Ask questions across a folder of PDFs**: pdf-mcp, or LlamaCloud MCP if your documents already live there.

## Install lines

ReadAnyDoc (needs [uv](https://docs.astral.sh/uv/) and your `ANTHROPIC_API_KEY`):

```json
{
  "mcpServers": {
    "readanydoc": {
      "command": "uvx",
      "args": ["--from", "readanydoc[engine,mcp]", "readanydoc", "mcp"],
      "env": {"ANTHROPIC_API_KEY": "your-key"}
    }
  }
}
```

Claude Code: `claude mcp add readanydoc -e ANTHROPIC_API_KEY=your-key -- readanydoc mcp`

Docling MCP: `uvx --from docling-mcp docling-mcp-server --transport stdio`

MarkItDown MCP: `pip install markitdown-mcp`

Full setup for Claude Desktop, Cursor and Windsurf: [Use ReadAnyDoc from Claude and Cursor](../get-started/mcp.md).

## Where the others are the better choice

- **Zero cost and nothing leaves the machine**: Docling MCP and MarkItDown MCP. ReadAnyDoc sends each page to the
  model account you configure.
- **Speed**: local converters answer in a second or two on digital PDFs; ReadAnyDoc takes 20-50 seconds a page in its
  default mode (about 8 in `model-only` mode).
- **URLs**: MarkItDown MCP and Docling MCP accept URLs; ReadAnyDoc's server reads local files only.
- **Generating documents**: Docling MCP has tools for that; ReadAnyDoc does not.

## Questions

**What is the best MCP server for parsing PDFs?**
For clean PDFs, free and local: Docling MCP. For scans, tables and fields with citations: ReadAnyDoc. For the
smallest possible setup: MarkItDown MCP.

**Is there an MCP server that extracts structured data from PDFs with citations?**
ReadAnyDoc's `extract_fields` does: JSON Schema in, values out, each with the source text, page, box and confidence.

**Is ReadAnyDoc's MCP server free?**
The server is free and open source (Apache-2.0). You pay your model provider for the pages it reads, about
$0.003-0.005 each.

**Where is ReadAnyDoc's MCP server listed?**
In the official [MCP Registry](https://registry.modelcontextprotocol.io) as `io.github.arpitpatel25/readanydoc`, and
on [Glama](https://glama.ai/mcp/servers/arpitpatel25/ReadAnyDoc).

## More comparisons

- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [All comparisons](index.md)
