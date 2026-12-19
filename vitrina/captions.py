import asyncio
import base64
import json

import httpx

from .prompts import CAPTION

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
FALLBACK_MODEL = "gemini-flash-lite-latest"
BUSY = {429, 500, 502, 503, 504}


async def write_captions(client: httpx.AsyncClient, key: str, model: str, image: bytes, note: str) -> dict[str, str]:
    body = {
        "contents": [
            {
                "parts": [
                    {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(image).decode()}},
                    {"text": CAPTION.format(note=note.replace('"', "'"))},
                ]
            }
        ],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.8},
    }
    # Gemini often answers 503 when busy: retry, then fall back to another model.
    models = (model, model, FALLBACK_MODEL)
    for attempt, name in enumerate(models):
        if attempt:
            await asyncio.sleep(2 * attempt)
        try:
            r = await client.post(URL.format(model=name), json=body, headers={"x-goog-api-key": key}, timeout=90)
        except httpx.TimeoutException:
            if attempt == len(models) - 1:
                raise
            continue
        if r.status_code not in BUSY:
            break
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text)
    return {"uz": str(data.get("uz", "")).strip(), "ru": str(data.get("ru", "")).strip()}
