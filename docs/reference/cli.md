# Command line

Installing the package adds a `readanydoc` command.

## `readanydoc parse`

```bash
readanydoc parse FILE [--mode engine|model-only] [--model M] [--effort E] [--model-options JSON]
                      [--handwriting-model M|none] [--pages 1,2,5] [--read-figures] [--citations] [--markdown]
```

Prints the Reducto-shaped JSON, or the document as Markdown with `--markdown`. `--read-figures` reads every figure in full (flowchart connections, chart values) at one more model call per figure: see [Figures](../guides/parse.md#figures). The command exits 0 even when the model could not read the file (a missing or wrong key); the warnings are printed on stderr (`read: page 0: empty read`), so check stderr in scripts; the [quickstart](../get-started/quickstart.md) lists the signs.

```bash
readanydoc parse invoice.pdf --markdown
readanydoc parse scan.pdf --mode model-only --model claude-sonnet-5-5
readanydoc parse long.pdf --model-options '{"max_tokens": 32000}'
```

## `readanydoc extract`

```bash
readanydoc extract FILE --schema SCHEMA.json [--instructions TEXT] [--extract-model M] [--no-citations]
                        [--mode ...] [--model ...] [--effort ...] [--pages ...]
```

`SCHEMA.json` is a JSON Schema file. Prints the extracted data with citations as JSON.

## `readanydoc mcp`

```bash
readanydoc mcp
```

Runs an MCP server on stdio with two tools, `parse_document` and `extract_fields`, for Claude Code, Claude Desktop,
Cursor and other MCP clients. Needs `pip install "readanydoc[engine,mcp]"`. See [MCP](../get-started/mcp.md).

## `readanydoc serve`

```bash
readanydoc serve [--host 127.0.0.1] [--port 8000]
```

Starts the Reducto-compatible server. Configure it with [environment variables](../deploy/configuration.md).

## `readanydoc cleanup`

```bash
readanydoc cleanup [--json]
```

Runs the server's clean-up pass by hand: expired uploads, results and caches.

## The star message

After the first successful `parse` or `extract` in a terminal, the command prints one line asking for a GitHub
star, once ever. It never appears in pipes, scripts, CI, the server, the MCP server or the Python library. Set
`READANYDOC_NO_STAR=1` to turn it off.
