from __future__ import annotations

from . import storage
from .bot import build_application
from .config import OWNER_ID, TELEGRAM_PROXY_URL, TOKEN


def main() -> None:
    if not TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN در فایل .env تنظیم نشده است.")
    if not OWNER_ID:
        raise SystemExit("TELEGRAM_OWNER_ID در فایل .env باید شناسه عددی مالک باشد.")

    storage.initialize()
    print("DNS WiFi Telegram Bot is running locally…")
    build_application(TOKEN, TELEGRAM_PROXY_URL).run_polling(
        allowed_updates=["message", "callback_query"]
    )


if __name__ == "__main__":
    main()
