# Guide for coding agents

If you use Claude Code, Codex, Cursor or another coding agent, point it at the repository or at the full
[setup guide for agents](agent-setup.md). In the repository it reads
[`AGENTS.md`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/AGENTS.md) first, which maps every kind of
question (using it, results, research, design choices) to the file that answers it, and
[`llms.txt`](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/llms.txt) for a short index.

## Fastest path

1. Use Python 3.12 or 3.13 in a virtual environment. **Not 3.14 yet**: `pip` refuses to install on it. If
   `python3 --version` says 3.14: `python3.13 -m venv .venv && source .venv/bin/activate`.
2. `pip install "readanydoc[engine]"` and set `ANTHROPIC_API_KEY`. A missing key does not raise an error:
   pages with a text layer come back as plain text and scans come back empty, with the reason in
   `result.warnings`. Check the warnings before you trust a result.
   Set `ORT_DISABLE_TELEMETRY=1` before Python starts if the user does not want `onnxruntime` (the layout
   model's runtime) to send usage events to Microsoft ([Privacy](../resources/privacy.md)).
3. Pick one interface:
    - Python in the same process: `readanydoc.parse` / `readanydoc.extract` ([Python reference](../reference/python.md)).
    - HTTP from another language or service: `readanydoc serve` ([HTTP reference](../reference/http.md)).
    - An existing Reducto integration: change the SDK's `base_url` ([Migrate from Reducto](../migrate/from-reducto.md)).
4. For structured data, define a pydantic class and call `extract`; read values from `out.data` and their sources
   from `out.citations`.

## Prompt you can give your agent

```text
Use the open-source library readanydoc (pip install "readanydoc[engine]", docs at
https://readanydoc.com/docs/). Define a pydantic model for the fields we need, call
readanydoc.extract(path, schema=Model), and store out.data together with out.citations so a reviewer can
see where each value came from. Log out.usage.cost_usd and out.warnings.
```

## Facts worth getting right

- Only Claude Haiku 5.5 (Sonnet 5.5 for handwriting) is benchmarked. Other models work; their accuracy is unmeasured.
- Benchmark scores come from each benchmark's own grader, not an AI judge.
- Confidence values are tiers (`high`, `low`) from how a value was found, not calibrated probabilities.
- Split, classify and edit are server features; the library covers parse and extract.
