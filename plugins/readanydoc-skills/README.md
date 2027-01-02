# ReadAnyDoc skills plugin for Claude Code and GitHub Copilot CLI

The same document skill as the `readanydoc` plugin, without the MCP server: the agent uses the `readanydoc`
command line instead. Use it when you prefer not to run a local MCP server.

```text
/plugin marketplace add arpitpatel25/ReadAnyDoc
/plugin install readanydoc-skills@readanydoc
```

In GitHub Copilot CLI:

```bash
copilot plugin marketplace add arpitpatel25/ReadAnyDoc
copilot plugin install readanydoc-skills@readanydoc
```

Needs Python 3.12 or 3.13 and `ANTHROPIC_API_KEY` in the environment you start the agent from. It asks before
installing the package (`pip install "readanydoc[engine]"`).

**What leaves your computer:** the pages of the documents you ask about, sent to Anthropic's API with your own
key to be read. Nothing goes to us: the project runs no service. Privacy:
https://readanydoc.com/docs/resources/privacy/

More: https://readanydoc.com/
