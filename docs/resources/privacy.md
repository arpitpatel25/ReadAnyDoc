---
title: Privacy
description: What ReadAnyDoc does with your documents and data.
---

# Privacy

ReadAnyDoc is open-source software that runs on your own computer or server. The project does not run a service and
does not receive your documents, results, API keys or usage.

- **Your documents** are read on your machine and sent only to the model provider you configure (Anthropic by
  default, OpenAI, or a self-hosted OpenAI-compatible server), under your own account and that provider's data terms.
  Point it at a self-hosted model to keep documents inside your network.
- **API keys** are read from your environment and are never written to logs, results or job records.
- **The server** (`readanydoc serve`) keeps uploads and results on your disk for the configured time and then deletes
  them; see [Security](../deploy/security.md).
- **The MCP server and the Claude Code plugin** read files on your computer only when your assistant calls a tool, and
  send them only to your model provider.
- **One dependency has its own usage reporting.** With the `engine` extra, the layout model runs on Microsoft's
  `onnxruntime`. Recent versions (seen with 1.31 on macOS, December 2026) create a device ID and a small event queue
  under `Microsoft/DeveloperTools/.onnxruntime` in your user data folder and report usage events to Microsoft
  (`mobile.events.data.microsoft.com`). That is onnxruntime's telemetry, not ReadAnyDoc's: it does not come to this
  project, and ReadAnyDoc does not pass it your documents. We have not inspected what the events contain. To switch
  it off, set `ORT_DISABLE_TELEMETRY=1` in the environment before Python starts; we tested that with this setting
  neither file is created. The plain install (`pip install readanydoc`, used with `mode="model-only"`) does not include onnxruntime.
- **This website** counts page views with GoatCounter and Cloudflare Web Analytics. Both say they work without cookies. The pages also
  load their fonts from Google Fonts, so your browser contacts Google when you open them.

Questions: [GitHub Discussions](https://github.com/arpitpatel25/ReadAnyDoc/discussions).
