"""Offline tests. Never contact a provider."""

import asyncio
import io
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock

import httpx
import openai
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import main, vision

client = TestClient(main.app)


def picture(fmt="JPEG"):
    stream = io.BytesIO()
    Image.new("RGB", (12, 10)).save(stream, fmt)
    return stream.getvalue()


def output(content='{"objects":[]}', cost=None):
    return NS(model="actual", usage=NS(cost=cost), choices=[NS(message=NS(content=content))])


@pytest.fixture(autouse=True)
def upstream(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-only")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setenv("VLM_MODEL", "vision-test")
    api = AsyncMock()
    api.__aenter__.return_value = api
    call = api.chat.completions.create
    call.return_value = output()
    monkeypatch.setattr(main, "AsyncOpenAI", lambda **kw: api)
    return call


def upload(data=None):
    return client.post("/analyze", files={"file": ("test.jpg", picture() if data is None else data, "image/jpeg")})


@pytest.mark.parametrize("fmt", ["JPEG", "PNG"])
def test_formats(upstream, fmt):
    upstream.return_value = output('{"objects":[{"name":"cup"},{"name":"Cup"}]}', 0.001)
    response = upload(picture(fmt))
    assert response.json() == {"objects": [{"name": "Cup"}]}
    args = upstream.call_args.kwargs
    assert args["model"] == "vision-test"
    assert args["messages"][0]["content"][1]["image_url"]["url"].startswith("data:image/" + fmt.lower())
    assert response.headers["x-model"] == "actual"
    assert response.headers["x-cost-usd"] == "0.001"


def test_missing_and_multiple(upstream):
    assert client.post("/analyze").status_code == 422
    assert client.post("/analyze", files=[("file", ("a", b"x"))] * 2).status_code == 422
    upstream.assert_not_called()


@pytest.mark.parametrize("data,status", [(b"", 422), (b"broken", 422), (picture()[:-50], 422),
                                         (picture("GIF"), 415), (b"x" * (vision.MAX_BYTES+1), 413)])
def test_input(upstream, data, status):
    assert upload(data).status_code == status
    upstream.assert_not_called()


def test_pixels(monkeypatch, upstream):
    monkeypatch.setattr(vision, "MAX_PIXELS", 100)
    assert upload().status_code == 413
    upstream.assert_not_called()


@pytest.mark.parametrize("raw", ["not json", "{}", '{"objects":[{"name":" "}]}',
                                 '{"objects":[],"secret":1}', None])
def test_invalid_output(upstream, raw):
    upstream.return_value = output(raw)
    response = upload()
    assert response.status_code == 502 and response.json()["code"] == "invalid_output"
    upstream.assert_awaited_once()


def error(status):
    req = httpx.Request("POST", "https://example.invalid")
    if status == 408:
        return openai.APITimeoutError(request=req)
    return openai.APIStatusError("private", response=httpx.Response(status, request=req), body=None)


@pytest.mark.parametrize("status,expected,attempts", [(401, 502, 1), (429, 503, 2), (408, 504, 2)])
def test_failure(upstream, status, expected, attempts):
    upstream.side_effect = error(status)
    response = upload()
    assert response.status_code == expected and upstream.await_count == attempts
    assert "private" not in response.text and "test-only" not in response.text
    upstream.side_effect = None
    assert upload().json() == {"objects": []}


def test_retry(upstream):
    upstream.side_effect = [error(503), output(cost=0.03)]
    response = upload()
    assert response.status_code == 200 and response.headers["x-attempts"] == "2"
    assert int(response.headers["x-latency-ms"]) >= 390
    assert response.headers["x-cost-usd"] == "N/A"


def test_missing_cost_and_configuration(monkeypatch):
    assert upload().headers["x-cost-usd"] == "N/A"
    monkeypatch.delenv("LLM_API_KEY")
    assert upload().status_code == 503


def test_deadline(monkeypatch, upstream):
    monkeypatch.setattr(main, "DEADLINE", 0.05)
    async def slow(**kwargs):
        await asyncio.sleep(2)
    upstream.side_effect = slow
    assert upload().status_code == 504


def test_docs():
    assert "SwaggerUIBundle" in client.get("/docs").text
    assert "multipart/form-data" in client.get("/openapi.json").json()["paths"]["/analyze"]["post"]["requestBody"]["content"]


def test_change_model(monkeypatch, upstream):
    monkeypatch.setenv("VLM_MODEL", "alternate-vision-model")
    assert upload().status_code == 200
    assert upstream.call_args.kwargs["model"] == "alternate-vision-model"


def test_demo_and_assets():
    page = client.get("/")
    assert "Copy JSON" in page.text
    for path in ("/static/app.js", "/static/style.css"):
        assert client.get(path).status_code == 200
