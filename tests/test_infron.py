"""The page reader and downstream tasks share a spec, but build separate requests."""

import json

import httpx
import pytest

from readanydoc.modelspec import ModelSpecError, make_spec
from readanydoc.readers import ReaderError, make_reader
from readanydoc.tasks.llm import LLMError, get_llm

MODEL = "openai/gpt-4.1-mini"
SPEC = f"infron:{MODEL}"


def test_infron_reader_and_task(monkeypatch):
    monkeypatch.setenv("INFRON_API_KEY", "infron-test")
    monkeypatch.setenv("OPENAI_API_KEY", "other-key")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://other.example/v1")
    spec = make_spec(SPEC, effort="high", options={"max_tokens": 400})
    seen = []

    def handle(request: httpx.Request):
        assert str(request.url) == "https://llm.onerouter.pro/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer infron-test"
        body = json.loads(request.content)
        assert body["model"] == MODEL and body["max_tokens"] == 400
        assert "max_completion_tokens" not in body and "reasoning_effort" not in body
        seen.append(body)
        reply = "Page 1" if len(seen) == 1 else '{"page": 1}'
        return httpx.Response(200, json={"choices": [{"message": {"content": reply}, "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 32, "completion_tokens": 6}})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        reader = make_reader(spec)
        reader._client = client
        assert reader.name == SPEC
        page = reader.read(b"\x89PNG\r\n\x1a\n" + b"\0" * 16)
        assert page.text == "Page 1" and page.usage.output_tokens == 6
        assert seen[0]["messages"][0]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,")
        task = get_llm(spec, client=client)
        assert task.name == SPEC
        assert task.complete("Extract a page number.", page.text).data == {"page": 1}
        assert len(seen) == 2

    assert make_reader("openai:gpt-5").base_url == "https://other.example/v1"
    assert get_llm("openai_compatible:test@http://localhost:8000/v1").api_key_env is None


@pytest.mark.parametrize("key", [None, "   "])
def test_infron_requires_its_own_key_before_sending(monkeypatch, key):
    if key is None:
        monkeypatch.delenv("INFRON_API_KEY", raising=False)
    else:
        monkeypatch.setenv("INFRON_API_KEY", key)
    monkeypatch.setenv("OPENAI_API_KEY", "other-key")
    with httpx.Client(transport=httpx.MockTransport(lambda _: pytest.fail("unexpected request"))) as client:
        reader = make_reader(SPEC)
        reader._client = client
        with pytest.raises(ReaderError, match="INFRON_API_KEY"):
            reader.read(b"page")
        with pytest.raises(LLMError, match="INFRON_API_KEY"):
            get_llm(SPEC, client=client).complete("system", "page")


@pytest.mark.parametrize("spec", ["infron:", SPEC + "@https://other.example/v1", SPEC + "#high"])
def test_infron_spec_is_unambiguous(spec):
    for factory in (make_reader, get_llm):
        with pytest.raises(ModelSpecError, match="infron:"):
            factory(spec)
