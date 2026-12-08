# ReadAnyDoc skills plugin for Claude Code

The same document skill as the `readanydoc` plugin, without the MCP server: Claude Code uses the `readanydoc`
command line instead. Use it when you prefer not to run a local MCP server.

```text
/plugin marketplace add arpitpatel25/ReadAnyDoc
/plugin install readanydoc-skills@readanydoc
```

Needs Python 3.12 or 3.13 and `ANTHROPIC_API_KEY` in the environment you start Claude Code from. Claude asks before
installing the package (`pip install "readanydoc[engine]"`).

**What leaves your computer:** the pages of the documents you ask about, sent to Anthropic's API with your own
key to be read. Nothing goes to us: the project runs no service. Privacy:
https://readanydoc.com/docs/resources/privacy/

More: https://readanydoc.com/
