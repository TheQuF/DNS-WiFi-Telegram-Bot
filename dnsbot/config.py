from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
OWNER_ID_RAW = os.getenv("TELEGRAM_OWNER_ID", "").strip()
DEVICE_NAME = os.getenv("DEVICE_NAME", "Android-Termux").strip() or "Android-Termux"
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", "data/results.db"))
TEST_TIMEOUT = float(os.getenv("TEST_TIMEOUT", "5"))

# Used only for Telegram Bot API traffic; DNS/site probes stay direct.
TELEGRAM_PROXY_URL = os.getenv("TELEGRAM_PROXY_URL", "").strip()

try:
    OWNER_ID = int(OWNER_ID_RAW)
except ValueError:
    OWNER_ID = 0

DEFAULT_DNS = [
    ("Cloudflare", "1.1.1.1"),
    ("Google", "8.8.8.8"),
    ("Quad9", "9.9.9.9"),
]
DEFAULT_SITES = ["https://example.com", "https://cloudflare.com", "https://www.wikipedia.org"]
