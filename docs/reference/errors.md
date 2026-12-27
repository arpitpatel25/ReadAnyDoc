# Errors

Errors use Reducto's documented body plus FastAPI's `detail`, so both styles of client work:

```json
{"error": {"message": "...", "type": "file_download_failure", "code": 400, "name": "PROCESSING_FAILED"},
 "detail": "..."}
```

400 bad URL / page range / config, 401 bad key, 403 bad file token, 404 unknown file or job, 409 job state,
410 deleted or expired job, 413 too large, 415 unsupported or damaged file, 422 validation
(`HTTPValidationError`), 442 password needed, 500 internal, 501 not implemented, 502 model provider error.
Failed jobs carry `error: {code, name, message, job_id}`.

## Common errors and fixes

| Status | Name | Fix |
|---|---|---|
| 400 | `INVALID_CONFIG` | a page range outside the document, an invalid URL or option |
| 401 | | missing or wrong `Authorization: Bearer` key |
| 413 | | file above `READANYDOC_MAX_UPLOAD_MB` |
| 415 | | unsupported or damaged file, or a converter (LibreOffice, HEIC decoder) is missing; the message names it |
| 442 | `DOCUMENT_PASSWORD_PROTECTED` | send `settings.document_password` |
| 502 | `LLM_PROVIDER_ERROR` | the model provider failed: check the key, rate limits and model name |
| 504 | `timeout` | the document took longer than `READANYDOC_DOCUMENT_TIMEOUT_SECONDS` |

## In the Python library

The codes above come from the HTTP server. `readanydoc.parse()` does not raise when the model cannot be reached: you get a result,
and `result.warnings` says what went wrong.

| Warning contains | Meaning | Fix |
|---|---|---|
| `ANTHROPIC_API_KEY is not set` | no key in the environment that runs Python | set `ANTHROPIC_API_KEY`. The `claude_cli` and `cached` readers it mentions are for development only |
| `authentication_error` | the key is wrong, or belongs to another provider | use an Anthropic key, or [choose another model](../deploy/configuration.md) |
| `text layer used instead` | the model did not read this page; you got the PDF's own text, without tables | fix the cause named in the warning before it, then run again |
| `empty read` | the page came back empty | the same; for a scan this usually means a missing or wrong key |

To stop on these in a script, copy the check from
[the quickstart](../get-started/quickstart.md#check-that-the-model-actually-read-the-page).
