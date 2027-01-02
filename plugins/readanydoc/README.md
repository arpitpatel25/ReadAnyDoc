# ReadAnyDoc plugin for Claude Code and Codex

Parse PDFs, scans, photos and Office files into Markdown, and extract typed fields with a citation for most values,
right inside Claude Code or Codex.

```text
/plugin marketplace add arpitpatel25/ReadAnyDoc
/plugin install readanydoc@readanydoc
```

Needs [uv](https://docs.astral.sh/uv/) (the server runs with `uvx`, nothing else to install) and `ANTHROPIC_API_KEY`
in the environment you start Claude Code from; the server reads it from there and sends it only to Anthropic.
The plugin pins ReadAnyDoc to an exact commit of this repository, with the local layout model and OCR (the `engine` extra).

The first start downloads about 370 MB, which can take longer than Claude Code waits for a server. Run this once in a terminal
first; when it prints the help text, start Claude Code:

```bash
uvx --from "readanydoc[engine,mcp] @ git+https://github.com/arpitpatel25/ReadAnyDoc@b266dcc6e95d1a404371d15c773ecc4974c48904" readanydoc --help
```

If you installed the plugin before 2 January 2027, remove it, run `/plugin marketplace update readanydoc` and install it again:
the earlier one stopped with "Error executing tool" on PDFs.

## Codex CLI

The same plugin works in Codex:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
codex plugin marketplace add arpitpatel25/ReadAnyDoc
codex plugin add readanydoc@readanydoc
```

Codex hands your `ANTHROPIC_API_KEY` to the server and gives a document up to 30 minutes.

Then ask, for example: *"Extract the invoice number, date and total from ~/Downloads/invoice.pdf with citations"*.

Includes the `readanydoc` MCP server (tools `parse_document`, `extract_fields`) and a `read-documents` skill that
tells Claude when and how to use them. More: https://readanydoc.com/
