from __future__ import annotations

from . import storage
from .bot import build_application
from .config import OWNER_ID, TOKEN


def main() -> None:
    if not TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN در فایل .env تنظیم نشده است.")
    if not OWNER_ID:
        raise SystemExit("TELEGRAM_OWNER_ID در فایل .env باید شناسه عددی مالک باشد.")
    storage.initialize()
    print("DNS WiFi Telegram Bot is running locally…")
    build_application(TOKEN).run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
