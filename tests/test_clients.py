import json

import httpx
import respx

from vitrina.captions import write_captions
from vitrina.higgsfield import BASE, Higgsfield


@respx.mock
async def test_upload_and_edit_image():
    respx.post(f"{BASE}/files/generate-upload-url").respond(
        json={"public_url": "https://cdn/x.jpg", "upload_url": "https://s3/put", "upload_headers": {"Content-Type": "image/jpeg"}}
    )
    put = respx.put("https://s3/put").respond(200)
    submit = respx.post(f"{BASE}/alibaba/qwen-image-3/edit").respond(
        json={"status": "queued", "status_url": f"{BASE}/requests/1/status"}
    )
    respx.get(f"{BASE}/requests/1/status").mock(
        side_effect=[
            httpx.Response(200, json={"status": "in_progress"}),
            httpx.Response(200, json={"status": "completed", "images": [{"url": "https://cdn/out.png"}]}),
        ]
    )
    hf = Higgsfield("id", "secret")
    url = await hf.upload(b"img")
    assert url == "https://cdn/x.jpg"
    assert "authorization" not in {k.lower() for k in put.calls[0].request.headers}
    out = await hf.edit_image("alibaba/qwen-image-3/edit", url, "studio")
    assert out == "https://cdn/out.png"
    req = submit.calls[0].request
    assert req.headers["authorization"] == "Key id:secret"
    assert json.loads(req.content)["image_urls"] == ["https://cdn/x.jpg"]


@respx.mock
async def test_failed_job_raises():
    respx.post(f"{BASE}/m").respond(json={"status_url": f"{BASE}/requests/2/status"})
    respx.get(f"{BASE}/requests/2/status").respond(json={"status": "nsfw"})
    hf = Higgsfield("id", "secret")
    try:
        await hf.edit_image("m", "u", "p")
    except Exception as e:
        assert "nsfw" in str(e)
    else:
        raise AssertionError("expected failure")


@respx.mock
async def test_captions_parse():
    text = json.dumps({"uz": "Yangi sumka", "ru": "Новая сумка"})
    respx.post(url__regex=r".*generateContent").respond(
        json={"candidates": [{"content": {"parts": [{"text": text}]}}]}
    )
    async with httpx.AsyncClient() as c:
        out = await write_captions(c, "k", "m", b"img", 'Sumka "250k"')
    assert out == {"uz": "Yangi sumka", "ru": "Новая сумка"}


@respx.mock
async def test_captions_fall_back_when_busy(monkeypatch):
    async def no_wait(_):
        return None

    monkeypatch.setattr("vitrina.captions.asyncio.sleep", no_wait)
    text = json.dumps({"uz": "a", "ru": "b"})
    respx.post(url__regex=r".*/m:generateContent").respond(503)
    respx.post(url__regex=r".*/gemini-flash-lite-latest:generateContent").respond(
        json={"candidates": [{"content": {"parts": [{"text": text}]}}]}
    )
    async with httpx.AsyncClient() as c:
        out = await write_captions(c, "k", "m", b"img", "")
    assert out == {"uz": "a", "ru": "b"}
