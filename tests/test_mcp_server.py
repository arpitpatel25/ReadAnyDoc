"""`readanydoc mcp`: the tools are registered and check their input before any model call."""
import asyncio
from pathlib import Path

import pytest

from readanydoc import mcp_server


def test_missing_file_is_refused_before_any_model_call(tmp_path):
    with pytest.raises(ValueError, match="no such file"):
        mcp_server.parse_document(str(tmp_path / "nope.pdf"))
    with pytest.raises(ValueError, match="no such file"):
        mcp_server.extract_fields(str(tmp_path / "nope.pdf"), {"type": "object", "properties": {}})


def test_server_lists_parse_and_extract():
    pytest.importorskip("mcp")
    server = mcp_server.build_server()
    tools = asyncio.run(server.list_tools())
    assert {t.name for t in tools} == {"parse_document", "extract_fields", "list_test_sets", "run_test"}


def test_cli_has_the_mcp_command():
    from readanydoc import cli
    with pytest.raises(SystemExit):
        cli.main(["mcp", "--help"])


def test_cli_extract_reads_instructions_from_a_file_and_passes_the_extract_options(tmp_path, monkeypatch, capsys):
    import json

    import readanydoc.library as lib
    from readanydoc import cli
    from readanydoc.library import ExtractResult, Usage

    seen = {}

    def fake_extract(path, schema, **kw):
        seen.update(kw)
        return ExtractResult(data={"a": 1}, usage=Usage(seconds=0.1),
                             review=[{"field": "a", "flag": "not_found_on_page", "detail": "x"}],
                             alternatives={"a": [{"value": "2", "note": "amendment"}]})

    monkeypatch.setattr(lib, "extract", fake_extract)
    monkeypatch.setenv("READANYDOC_NO_STAR", "1")
    (tmp_path / "rules.md").write_text("Use the billing contact, not the signer.\n" * 50)
    (tmp_path / "s.json").write_text('{"type": "object", "properties": {"a": {"type": "number"}}}')
    cli.main(["extract", str(tmp_path / "x.pdf"), "--schema", str(tmp_path / "s.json"),
              "--instructions", "@" + str(tmp_path / "rules.md")])
    assert seen["instructions"].startswith("Use the billing contact") and len(seen["instructions"]) > 1000
    assert seen["review"] is False and seen["alternatives"] is False and seen["derived_values"] is True
    out = json.loads(capsys.readouterr().out)
    assert set(out) == {"data", "citations", "usage"}  # only what was asked for
    cli.main(["extract", str(tmp_path / "x.pdf"), "--schema", str(tmp_path / "s.json"), "--review",
              "--alternatives", "a", "--printed-only"])
    assert seen["review"] is True and seen["alternatives"] == ["a"] and seen["derived_values"] is False
    out = json.loads(capsys.readouterr().out)
    assert out["review"][0]["flag"] == "not_found_on_page" and out["alternatives"]["a"][0]["value"] == "2"


def test_mcp_extract_lists_the_values_to_check(monkeypatch):
    import readanydoc
    from readanydoc.library import ExtractResult, Usage

    review = [{"field": "d", "flag": "ambiguous_date", "detail": "printed as 03/04/2025"}]
    seen = {}

    def fake(*a, **k):
        seen.update(k)
        return ExtractResult(data={}, usage=Usage(seconds=0), review=review)

    monkeypatch.setattr(readanydoc, "extract", fake)
    monkeypatch.setattr(mcp_server, "_path", lambda p: p)
    out = mcp_server.extract_fields("x.pdf", {"type": "object", "properties": {}})
    assert out["to_check"] == review and seen["review"] is True and "alternatives" not in out
    assert seen["read_figures"] is False  # figures are read in full only when asked
    mcp_server.extract_fields("x.pdf", {"type": "object", "properties": {}}, read_figures=True)
    assert seen["read_figures"] is True


class _FakeStream:
    """Stands in for httpx.stream: a response with a status and body chunks, no network."""

    def __init__(self, status, chunks, seen):
        self.status_code, self._chunks, self._seen = status, chunks, seen
        self.headers = {}

    def __call__(self, method, url, **kw):
        self._seen.update(method=method, url=url, **kw)
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def iter_bytes(self, n):
        yield from self._chunks


def test_https_url_is_downloaded_to_a_temporary_file_and_removed(monkeypatch):
    import httpx
    import readanydoc
    from types import SimpleNamespace

    seen, fetched = {}, {}
    monkeypatch.setattr("readanydoc.api.inputs._is_private", lambda host: False)
    monkeypatch.setattr(httpx, "stream", _FakeStream(200, [b"%PDF-1.4 ", b"body"], seen))

    def fake_parse(path, **kw):
        fetched["path"] = path
        fetched["bytes"] = Path(path).read_bytes()
        return SimpleNamespace(markdown="# x", pages=1, warnings=[], usage=SimpleNamespace(cost_usd=0, seconds=0))

    monkeypatch.setattr(readanydoc, "parse", fake_parse)
    out = mcp_server.parse_document("https://example.com/files/invoice.pdf")
    assert seen["url"] == "https://example.com/files/invoice.pdf" and seen["follow_redirects"] is False
    assert Path(fetched["path"]).name == "invoice.pdf" and fetched["bytes"] == b"%PDF-1.4 body"
    assert not Path(fetched["path"]).exists()  # the temporary folder is deleted after the call
    assert out["markdown"] == "# x"


def test_https_url_to_a_private_address_is_refused_before_download(monkeypatch):
    seen = {}
    monkeypatch.setattr(mcp_server.httpx, "stream", _FakeStream(200, [b"x"], seen))
    monkeypatch.setattr("readanydoc.api.inputs._is_private", lambda host: True)
    with pytest.raises(ValueError, match="private addresses are not allowed"):
        mcp_server.extract_fields("https://intranet.example/a.pdf", {"type": "object", "properties": {}})
    assert seen == {}  # nothing was requested


def test_https_url_over_the_size_limit_is_refused(monkeypatch):
    seen = {}
    monkeypatch.setenv("READANYDOC_MAX_UPLOAD_MB", "1")
    monkeypatch.setattr("readanydoc.api.inputs._is_private", lambda host: False)
    monkeypatch.setattr(mcp_server.httpx, "stream", _FakeStream(200, [b"x" * (1 << 20)] * 3, seen))
    with pytest.raises(ValueError, match="byte limit"):
        mcp_server.parse_document("https://example.com/big.pdf")


def test_https_url_http_error_is_reported(monkeypatch):
    seen = {}
    monkeypatch.setattr("readanydoc.api.inputs._is_private", lambda host: False)
    monkeypatch.setattr(mcp_server.httpx, "stream", _FakeStream(404, [], seen))
    with pytest.raises(ValueError, match="download failed: HTTP 404"):
        mcp_server.parse_document("https://example.com/missing.pdf")


def test_https_redirect_to_a_private_address_is_refused(monkeypatch):
    requested = []

    class Resp:
        def __init__(self, status, headers):
            self.status_code, self.headers = status, headers

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def iter_bytes(self, n):
            yield b"x"

    def fake_stream(method, url, **kw):
        requested.append(url)
        if url == "https://example.com/a.pdf":  # the public link redirects to a link-local address
            return Resp(302, {"location": "https://169.254.169.254/latest/meta-data/"})
        return Resp(200, {})

    monkeypatch.setattr("readanydoc.api.inputs._is_private", lambda host: host == "169.254.169.254")
    monkeypatch.setattr(mcp_server.httpx, "stream", fake_stream)
    with pytest.raises(ValueError, match="private addresses are not allowed"):
        mcp_server.parse_document("https://example.com/a.pdf")
    assert requested == ["https://example.com/a.pdf"]  # the private target was never requested


def test_plain_http_is_not_fetched(tmp_path):
    with pytest.raises(ValueError, match="no such file"):
        mcp_server.parse_document("http://example.com/a.pdf")
