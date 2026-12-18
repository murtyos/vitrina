import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _ids(raw: str) -> set[int]:
    return {int(x) for x in raw.replace(" ", "").split(",") if x}


@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    hf_key_id: str = os.getenv("HF_API_KEY_ID", "")
    hf_key_secret: str = os.getenv("HF_API_KEY_SECRET", "")
    gemini_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    image_model: str = os.getenv("IMAGE_MODEL", "alibaba/qwen-image-3/edit")
    video_model: str = os.getenv("VIDEO_MODEL", "kling-video/v4.5-preview/image-to-video")
    video_seconds: int = int(os.getenv("VIDEO_SECONDS", "5"))
    video_draft: bool = os.getenv("VIDEO_DRAFT", "1") == "1"
    admin_ids: set[int] = field(default_factory=lambda: _ids(os.getenv("ADMIN_IDS", "")))
    free_packs: int = int(os.getenv("FREE_PACKS", "0"))
    free_videos: int = int(os.getenv("FREE_VIDEOS", "0"))
    price_pack: int = int(os.getenv("PRICE_PACK", "10000"))
    price_video: int = int(os.getenv("PRICE_VIDEO", "10000"))
    stars_pack: int = int(os.getenv("STARS_PACK", "50"))
    stars_video: int = int(os.getenv("STARS_VIDEO", "50"))
    pay_card: str = os.getenv("PAY_CARD", "")
    pay_card_name: str = os.getenv("PAY_CARD_NAME", "")
    contact: str = os.getenv("CONTACT") or "murtyos"
    db_path: Path = Path(os.getenv("DB_PATH", "data/vitrina.db"))


settings = Settings()
