# Use it from Claude, Cursor and other assistants (MCP)

`readanydoc mcp` runs ReadAnyDoc as an [MCP](https://modelcontextprotocol.io) server, so an AI assistant can read
your documents directly in a chat, without code.

It adds two tools that work on files on your computer:

| Tool | What it returns |
|---|---|
| `parse_document(path, mode?, pages?)` | the document as Markdown (tables as HTML), page count, warnings, cost |
| `extract_fields(path, schema, instructions?, array_extract?, mode?)` | values for a JSON Schema, each with citations (text, page box, confidence), warnings, cost |

## Install

```bash
pip install "readanydoc[engine,mcp]"
```

`pip install "readanydoc[engine]"` is enough: the MCP server has been part of the base install since 0.1.5, and the `mcp` extra is kept so older commands keep working.

The server uses your own `ANTHROPIC_API_KEY` (or `OPENAI_API_KEY` for OpenAI models), passed in its environment.

## Claude Code

The plugin adds the server and a skill that tells Claude when to use it. It needs [uv](https://docs.astral.sh/uv/) and
`ANTHROPIC_API_KEY` in the environment you start Claude Code from:

```text
/plugin marketplace add arpitpatel25/ReadAnyDoc
/plugin install readanydoc@readanydoc
```

Or add only the server:

```bash
claude mcp add readanydoc -e ANTHROPIC_API_KEY=your-key -- readanydoc mcp
```

## Codex CLI

```bash
pip install "readanydoc[engine]"
codex mcp add readanydoc --env ANTHROPIC_API_KEY=your-key -- readanydoc mcp
```

Codex stops a tool after 60 seconds unless told otherwise, and a parse typically takes 20 to 50 seconds a page. So add a
longer limit under the entry that command wrote to `~/.codex/config.toml`:

```toml
[mcp_servers.readanydoc]
command = "readanydoc"
args = ["mcp"]
tool_timeout_sec = 1800                            # 30 minutes
```

If Codex does not see your virtual environment, use the full path from `which readanydoc`. `codex mcp list` shows whether
it is there. Checked with Codex CLI 0.180.0 on 27 December 2026.

## Claude Desktop, Cursor, Windsurf and other clients

Add this to the client's MCP configuration (`claude_desktop_config.json`, `.cursor/mcp.json`, ...). With [uv](https://docs.astral.sh/uv/) installed nothing else is needed; or `pip install "readanydoc[engine,mcp]"` and use
`"command": "readanydoc", "args": ["mcp"]` (the full path from `which readanydoc` if the client does not see your
virtual environment).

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

## Try it

Ask the assistant, for example: *"Extract the invoice number, date and total from ~/Downloads/invoice.pdf with
citations"* or *"Parse ~/Documents/report.pdf and summarise the tables on page 3"*.

## Also listed in

The official [MCP Registry](https://registry.modelcontextprotocol.io) as `io.github.arpitpatel25/readanydoc`.

## Compared with other PDF MCP servers

Docling MCP, MarkItDown MCP, pdf-mcp and LlamaCloud MCP side by side: [MCP servers for parsing PDFs](../compare/pdf-mcp-servers.md).

## Notes

- Files are read from the local disk only; the server does not fetch URLs.
- A parse can take from a few seconds to minutes on long documents. `mode="model-only"` is faster.
- Check `warnings` in every result. Confidence is `high` or `low`, not a probability.

> If ReadAnyDoc saved you time, a [star on GitHub](https://github.com/arpitpatel25/ReadAnyDoc) helps other developers find it.
