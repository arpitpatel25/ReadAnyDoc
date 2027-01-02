# Use it from Claude, Cursor and other assistants (MCP)

`readanydoc mcp` runs ReadAnyDoc as an [MCP](https://modelcontextprotocol.io) server, so an AI assistant can read
your documents directly in a chat, without code.

It adds two tools that work on files on your computer:

| Tool | What it returns |
|---|---|
| `parse_document(path, mode?, pages?)` | the document as Markdown (tables as HTML), page count, warnings, cost |
| `extract_fields(path, schema, instructions?, array_extract?, mode?)` | values for a JSON Schema, most with citations (text, page box, confidence), warnings, cost |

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

The first start downloads about 370 MB, which can take longer than Claude Code waits. Run this once in a terminal first; it ends
with the help text:

```bash
uvx --from "readanydoc[engine,mcp] @ git+https://github.com/arpitpatel25/ReadAnyDoc@b266dcc6e95d1a404371d15c773ecc4974c48904" readanydoc --help
```

If you installed the plugin before 2 January 2027, remove it, run `/plugin marketplace update readanydoc` and install it again: the
earlier one stopped with "Error executing tool" on PDFs.

Or add only the server:

```bash
claude mcp add readanydoc -e ANTHROPIC_API_KEY=your-key -- readanydoc mcp
```

## Codex CLI

The same plugin works in Codex. It needs [uv](https://docs.astral.sh/uv/) and `ANTHROPIC_API_KEY` in the environment you start
Codex from; it passes the key on and gives a document up to 30 minutes:

```bash
codex plugin marketplace add arpitpatel25/ReadAnyDoc
codex plugin add readanydoc@readanydoc
```

Or add only the server:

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
it is there. Checked with Codex CLI 0.180.0: the server on 27 December 2026, the plugin on 2 January 2027 (Codex started the server and
read a PDF's own text through it; no model read a page in that check).

## Gemini CLI

Install the extension. It needs [uv](https://docs.astral.sh/uv/):

```bash
gemini extensions install https://github.com/arpitpatel25/ReadAnyDoc
```

Gemini asks for your Anthropic key and keeps it in the system keychain. To use an `ANTHROPIC_API_KEY` from your environment
instead, add `--skip-settings` to the command. Gemini drives the conversation, and the pages go to Claude on your Anthropic account. The first
start downloads about 370 MB. A document may take up to 30 minutes.

`gemini mcp list` should show `readanydoc` as connected. Checked with Gemini CLI 0.74.1 on 2 January 2027: install, connection and
the key reaching the server. No model read a page in that check.

## GitHub Copilot CLI

Install the skills plugin. It has no MCP server: Copilot runs the `readanydoc` command line itself, and asks before it installs the
Python package.

```bash
copilot plugin marketplace add arpitpatel25/ReadAnyDoc
copilot plugin install readanydoc-skills@readanydoc
```

Start Copilot from a terminal where `ANTHROPIC_API_KEY` is set. Copilot drives the conversation, and the pages go to Claude on your
Anthropic account. For the MCP server instead, run `pip install "readanydoc[engine]"` and then:

```bash
copilot mcp add readanydoc --env ANTHROPIC_API_KEY=your-key --timeout 1800000 -- readanydoc mcp
```

The timeout gives a document up to 30 minutes.

Checked with Copilot CLI 1.0.129 on 2 January 2027: the plugin installs and Copilot lists its skill, and the server entry is saved.
No document was read through Copilot in that check.

## Claude Desktop, Cursor, Windsurf and other clients

One click for Cursor, VS Code and LM Studio. It needs [uv](https://docs.astral.sh/uv/). Each app shows the settings before it adds
them: in Cursor and LM Studio replace `your-key` with your Anthropic key; VS Code asks for it. In LM Studio your local model drives
the chat, and the pages still go to Claude.

[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/install-mcp?name=readanydoc&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyItLWZyb20iLCJyZWFkYW55ZG9jW2VuZ2luZV0iLCJyZWFkYW55ZG9jIiwibWNwIl0sImVudiI6eyJBTlRIUk9QSUNfQVBJX0tFWSI6InlvdXIta2V5In19)
[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_Server-0098FF?style=flat-square)](https://insiders.vscode.dev/redirect/mcp/install?name=readanydoc&inputs=%5B%7B%22id%22%3A%22anthropic_key%22%2C%22type%22%3A%22promptString%22%2C%22description%22%3A%22Anthropic%20API%20key%22%2C%22password%22%3Atrue%7D%5D&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22readanydoc%5Bengine%5D%22%2C%22readanydoc%22%2C%22mcp%22%5D%2C%22env%22%3A%7B%22ANTHROPIC_API_KEY%22%3A%22%24%7Binput%3Aanthropic_key%7D%22%7D%7D)
[![Add to LM Studio](https://files.lmstudio.ai/deeplink/mcp-install-light.svg)](https://lmstudio.ai/install-mcp?name=readanydoc&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyItLWZyb20iLCJyZWFkYW55ZG9jW2VuZ2luZV0iLCJyZWFkYW55ZG9jIiwibWNwIl0sImVudiI6eyJBTlRIUk9QSUNfQVBJX0tFWSI6InlvdXIta2V5In19)

For any other client, or by hand:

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

## When it says "Error executing tool"

That is all the assistant gets to see, whatever went wrong. The reason is in the client's log for the server, or run the same
file in a terminal with the same key; the last line names it:

```bash
uvx --from "readanydoc[engine,mcp]" readanydoc parse /full/path/to/file.pdf
```

| Last line | What to do |
|---|---|
| `FileNotFoundError` | give the assistant the full path, and check that the file is on this computer |
| `Anthropic API error 401 ... invalid x-api-key` | fix the key in the client's settings and restart the client |
| `cannot open PDF ... the file is damaged` | open the file in a viewer and save it again |

`extract_fields` stops when the key is wrong. `parse_document` does not: it returns the PDF's own text, or nothing for a scan, and
says so in `warnings`. So an empty answer for a scan usually means the key is wrong, not that the page is blank.

## Also listed in

The official [MCP Registry](https://registry.modelcontextprotocol.io) as `io.github.arpitpatel25/readanydoc`.

## Compared with other PDF MCP servers

Docling MCP, MarkItDown MCP, pdf-mcp and LlamaCloud MCP side by side: [MCP servers for parsing PDFs](../compare/pdf-mcp-servers.md).

## Notes

- Files are read from the local disk only; the server does not fetch URLs.
- A parse can take from a few seconds to minutes on long documents. `mode="model-only"` is faster.
- Check `warnings` in every result. Confidence is `high` or `low`, not a probability.

> If ReadAnyDoc saved you time, a [star on GitHub](https://github.com/arpitpatel25/ReadAnyDoc) helps other developers find it.
