# Installing the ReadAnyDoc MCP server (for AI agents)

These steps set up the `readanydoc` MCP server for an MCP client (Cline, Claude Desktop, Cursor, Windsurf, Claude Code).

## What it needs

- [uv](https://docs.astral.sh/uv/) (`uvx` runs the server; nothing else to install). uv picks a supported Python by itself: ReadAnyDoc needs Python 3.12 or 3.13 and pip refuses 3.14.
- A model provider key in the server's environment: `ANTHROPIC_API_KEY` (Claude Haiku 5.5 is the default model). `OPENAI_API_KEY` works for OpenAI models. Ask the user for the key; never invent one.

## Configuration

Add this to the client's MCP settings (for Cline: `cline_mcp_settings.json`):

```json
{
  "mcpServers": {
    "readanydoc": {
      "command": "uvx",
      "args": ["--from", "readanydoc[engine]", "readanydoc", "mcp"],
      "env": {"ANTHROPIC_API_KEY": "<the user's key>"}
    }
  }
}
```

Without uv: `pip install "readanydoc[engine]"` in a Python 3.12 or 3.13 environment, then use `"command": "readanydoc", "args": ["mcp"]` (the full path from `which readanydoc` if the client does not see the virtual environment).

## Check it works

- The server lists four tools. The two for documents are `parse_document(path, mode?, pages?)` and `extract_fields(path, schema, instructions?, array_extract?, mode?)`; `list_test_sets` and `run_test` run the public test sets. The first two read files from the local disk; they do not fetch URLs.
- The first parse downloads the package and a layout model (about 160 MB) once.
- A missing or wrong key does not raise an error: results come back weaker (text-layer fallback, empty scans). Check `warnings` in the result; a line containing `is not set` or `authentication_error` means the key is missing or wrong.

More: [MCP setup page](https://readanydoc.com/docs/get-started/mcp/) · [agent setup for libraries](AGENT_SETUP.md)
