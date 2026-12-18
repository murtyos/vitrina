import base64
import json

import httpx

from .prompts import CAPTION

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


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
    r = await client.post(URL.format(model=model), json=body, headers={"x-goog-api-key": key}, timeout=60)
    r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text)
    return {"uz": str(data.get("uz", "")).strip(), "ru": str(data.get("ru", "")).strip()}
