import asyncio
import random
import uuid

import httpx

BASE = "https://api.higgsfield.ai"
TERMINAL = {"completed", "failed", "nsfw", "canceled"}


class HiggsfieldError(Exception):
    pass


class Higgsfield:
    def __init__(self, key_id: str, key_secret: str, client: httpx.AsyncClient | None = None):
        self._headers = {"Authorization": f"Key {key_id}:{key_secret}"}
        self._client = client or httpx.AsyncClient(timeout=60)

    async def upload(self, data: bytes, content_type: str = "image/jpeg") -> str:
        r = await self._client.post(
            f"{BASE}/files/generate-upload-url",
            json={"content_type": content_type},
            headers=self._headers,
        )
        r.raise_for_status()
        info = r.json()
        # The presigned URL must not receive our credentials.
        put = await self._client.put(info["upload_url"], content=data, headers=info["upload_headers"], timeout=120)
        put.raise_for_status()
        return info["public_url"]

    async def submit(self, model: str, body: dict) -> str:
        r = await self._client.post(
            f"{BASE}/{model}",
            json=body,
            headers={**self._headers, "Idempotency-Key": str(uuid.uuid4())},
        )
        if r.status_code == 403:
            raise HiggsfieldError("balance")
        r.raise_for_status()
        return r.json()["status_url"]

    async def wait(self, status_url: str, timeout: float = 600) -> dict:
        delay = 2.0
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while True:
            r = await self._client.get(status_url, headers=self._headers)
            r.raise_for_status()
            data = r.json()
            if data["status"] in TERMINAL:
                if data["status"] != "completed":
                    raise HiggsfieldError(data["status"])
                return data
            if loop.time() > deadline:
                raise HiggsfieldError("timeout")
            await asyncio.sleep(delay + random.uniform(0, 0.5))
            delay = min(delay * 1.5, 10.0)

    async def edit_image(self, model: str, image_url: str, prompt: str, aspect_ratio: str = "3:4") -> str:
        status_url = await self.submit(
            model,
            {"prompt": prompt, "image_urls": [image_url], "resolution": "1k", "aspect_ratio": aspect_ratio},
        )
        result = await self.wait(status_url, timeout=300)
        return result["images"][0]["url"]

    async def image_to_video(self, model: str, image_url: str, prompt: str, seconds: int, draft: bool) -> str:
        body = {"image_url": image_url, "prompt": prompt, "duration": seconds}
        if draft:
            body["draft"] = True
        else:
            body["resolution"] = "1080p"
        status_url = await self.submit(model, body)
        result = await self.wait(status_url, timeout=900)
        return result["video"]["url"]

    async def download(self, url: str) -> bytes:
        r = await self._client.get(url, timeout=120)
        r.raise_for_status()
        return r.content
