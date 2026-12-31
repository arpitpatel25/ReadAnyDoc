---
title: Self-hosted document AI for HIPAA data, and what "self-hosted" really means
description: Most "self-hosted" document AI still sends page images to a hosted model. Three setups for PHI with ReadAnyDoc (your model on your own GPUs, a provider under a BAA, or a cloud model in your own account), what leaves your network in each, and what the software does and does not do for compliance.
---

# Self-hosted document AI for HIPAA data

**"Self-hosted" usually means the parser. The pages still go somewhere.**
Most document AI that reads scans well does it with a vision model. If that model is someone else's API, every
page image of every patient record leaves your network, whatever runs on your servers.

ReadAnyDoc is a library and a server you run yourself (Apache-2.0). Where the pages go is your choice of model, and
this page is about that choice. Nothing is sent to the ReadAnyDoc project in any setup: no telemetry, no account.
One dependency does report usage to its own vendor unless you switch it off: see
[the onnxruntime setting](#switch-off-onnxruntime-telemetry) below.

## Three setups for PHI

| Setup | Page images go to | What you need |
|---|---|---|
| 1. Your own vision model on your own GPUs | nowhere outside your network | a GPU server running an OpenAI-compatible model server (vLLM, SGLang, Ollama) |
| 2. A model provider under a BAA | that provider, under your agreement | a Business Associate Agreement and the provider's HIPAA-eligible configuration |
| 3. A cloud model in your own cloud account | your cloud account's model service | the cloud's HIPAA-eligible services and its BAA with you |

HIPAA compliance is about your whole system and your agreements, not a property of a library. No software makes you
compliant by being installed, including this one. Ask your compliance owner which of these your organisation accepts.

## Setup 1: nothing leaves your network

Run a vision model behind an OpenAI-compatible endpoint inside your network, and point ReadAnyDoc at it:

```bash
pip install "readanydoc[engine]"
```

```python
import readanydoc

LOCAL = "openai_compatible:Qwen/Qwen2.5-VL-7B-Instruct@http://10.0.0.5:8001/v1"   # your server

result = readanydoc.parse(
    "intake_form.pdf",
    model=LOCAL,                 # every page
    handwriting_model=LOCAL,     # handwritten pages: the default is Claude Sonnet on Anthropic's API
)                                # (or handwriting_model=None to read them like any other page)
print(result.markdown)
# extract() also takes extract_model=LOCAL; its default is Claude Haiku on Anthropic's API
```

<a id="switch-off-onnxruntime-telemetry"></a>
**Switch off onnxruntime telemetry.** The local layout model runs on Microsoft's `onnxruntime`, and recent versions
(seen with 1.31 on macOS) report usage events to Microsoft (`mobile.events.data.microsoft.com`) and keep a device
ID on disk. It is not ReadAnyDoc's telemetry and ReadAnyDoc does not pass it your documents, but we have not
inspected the events, so for PHI turn it off and block outbound traffic anyway:

```bash
export ORT_DISABLE_TELEMETRY=1     # before Python or `readanydoc serve` starts; in Docker, set it in `environment:`
```

With that set, onnxruntime creates neither the device ID nor the event queue (tested December 2026). "Nothing
leaves your network" holds only with this setting or with egress blocked.

**Set every model, not just the page model.** Handwritten pages and extraction have their own models, and their
defaults are hosted Claude models. If only `model=` points at your server, a page detected as handwritten still
goes to Anthropic.

The server reads the same specs from three environment variables; set all three, including in
[Docker](../deploy/docker.md):

```bash
LOCAL="openai_compatible:<model>@<url>"
READANYDOC_READER="$LOCAL" READANYDOC_HANDWRITING_READER="$LOCAL" READANYDOC_TASK_LLM="$LOCAL" readanydoc serve
```

`READANYDOC_TASK_LLM` covers extract, split, classify and edit, and figure prompts fall back to it.

Two things to set up once:

- **The layout model** (about 180 MB, Apache-2.0) is downloaded from Hugging Face on the first engine run. The OCR models come with
  the `pip` install.
  On a machine with no internet access, copy `~/.cache/readanydoc` from a machine that has it and set
  `READANYDOC_LAYOUT_NO_DOWNLOAD=1`. No document content is involved in that download.
- **Accuracy is yours to measure.** Our published numbers use Claude Haiku 5.5; a self-hosted model has not been
  measured through ReadAnyDoc. Run [`readanydoc bench`](../guides/testing.md) on a sample of your own documents (with
  synthetic or de-identified data) before you rely on it.

## Setup 2 or 3: a hosted model under an agreement

The default model is Claude Haiku through Anthropic's API, with your own key. Whether that is acceptable for PHI
depends on your agreement with the provider (a BAA, and the data-retention terms that come with it), not on
ReadAnyDoc. The same applies to OpenAI or a cloud provider's model service. ReadAnyDoc calls only the endpoint you
configure.

## What the software does for you either way

| | |
|---|---|
| Runs on your machines | library, HTTP server and MCP server, all local |
| Keys | read from the environment, never written to logs, results or job records |
| Stored documents (server) | uploads expire after 24 hours, results after 12 by default; `DELETE /job/{id}` removes them at once |
| Network fetches | URL inputs that resolve to private addresses are refused by default |
| Access | set `READANYDOC_API_KEY` before the server is reachable by anyone else |
| Evidence for review | every extracted value can carry a citation box, so a reviewer checks the source instead of re-reading the record |

Details: [security](../deploy/security.md), [configuration](../deploy/configuration.md).

## What it does not do

- It does not sign a BAA. It is software you run, not a service; there is no ReadAnyDoc company processing your data.
- It does not de-identify documents.
- It is not certified (SOC 2, HITRUST). If you need a certified vendor, check the hosted services' own compliance
  pages; [how they compare on features and price](../compare/cloud-document-ai.md).
- It is slower than hosted parsers: 20-50 seconds a page with the default model.

## Questions

**Is there a self-hosted document AI that keeps PHI inside my network?**
Yes, if the model is also self-hosted: ReadAnyDoc with a vision model on your own server (setup 1), or local
parsers such as Docling, Marker and MinerU ([compared](../compare/open-source-parsers.md)).

**Is ReadAnyDoc HIPAA compliant?**
That question applies to your deployment and agreements, not to a library. ReadAnyDoc sends documents only to the
model you configure and to nothing else.

**Can I use Claude for PHI?**
Only under the agreement and configuration your organisation has with Anthropic (or with the cloud that serves the
model). Check that first; ReadAnyDoc does not change it.

## Next

- [Security](../deploy/security.md) · [Docker](../deploy/docker.md) · [Choosing models](../concepts/models.md)
- [Scanned documents and handwriting](scanned-documents.md)
