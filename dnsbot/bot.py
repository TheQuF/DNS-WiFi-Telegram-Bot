from __future__ import annotations

import asyncio
import ipaddress
from urllib.parse import urlparse

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.request import HTTPXRequest
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from . import storage
from .config import DEVICE_NAME, OWNER_ID
from .engine import run_test

_test_lock = asyncio.Lock()


def _panel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("▶️ شروع تست", callback_data="panel:test"),
            InlineKeyboardButton("📱 وضعیت دستگاه", callback_data="panel:status"),
        ],
        [
            InlineKeyboardButton("🌐 DNSها", callback_data="panel:dns"),
            InlineKeyboardButton("🔗 دامنه‌ها و سایت‌ها", callback_data="panel:sites"),
        ],
        [
            InlineKeyboardButton("🧾 تاریخچه", callback_data="panel:history"),
            InlineKeyboardButton("ℹ️ راهنما", callback_data="panel:help"),
        ],
    ])


def owner_only(fn):
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        if not user or user.id != OWNER_ID:
            if update.effective_message:
                await update.effective_message.reply_text("⛔ دسترسی غیرمجاز.")
            return
        return await fn(update, context)
    return wrapped


def _dns_text() -> str:
    rows = storage.dns_servers()
    if not rows:
        return "فهرست DNS خالی است."
    return "🌐 DNSهای ثبت‌شده\n\n" + "\n".join(
        f"• {name} — {ip}" for ip, name in rows
    )


def _sites_text() -> str:
    rows = storage.sites()
    if not rows:
        return "هنوز دامنه‌ای ثبت نشده است."
    return "🔗 دامنه‌ها و سایت‌های آزمایشی\n\n" + "\n".join(
        f"{i}. {url}" for i, url in enumerate(rows, 1)
    )


def _history_text() -> str:
    rows = storage.recent_results(10)
    if not rows:
        return "هنوز نتیجه‌ای ثبت نشده است."
    lines = ["🧾 ۱۰ نتیجه آخر", ""]
    for row in rows:
        state = "✅" if row["success"] else "❌"
        latency = f'{row["latency_ms"]:.1f} ms' if row["latency_ms"] is not None else "—"
        lines.append(
            f'{state} {row["dns_name"]} | {row["protocol"]} | {row["domain"]}\n'
            f'   پاسخ DNS: {latency}'
        )
    return "\n".join(lines)


def _format_test_results(results: list[dict[str, object]]) -> str:
    passed = sum(1 for item in results if item["success"])
    total = len(results)
    lines = [
        f"📊 گزارش تست — {DEVICE_NAME}",
        f"موفقیت اتصال سایت: {passed} از {total}",
        "",
        "جزئیات (حداکثر ۱۵ مورد):",
    ]
    for item in results[:15]:
        mark = "✅" if item["success"] else "❌"
        latency = (
            f'{item["latency"]:.1f} ms'
            if isinstance(item["latency"], (float, int))
            else "بدون پاسخ"
        )
        lines.append(
            f'{mark} {item["dns"]} | {item["protocol"]}\n'
            f'   {item["domain"]} — DNS: {latency}'
        )
    if total > 15:
        lines.append(f"\n… و {total - 15} نتیجه دیگر؛ برای مشاهده از /history استفاده کن.")
    lines.append("\nتوجه: موفقیت یعنی اتصال HTTP پاسخ داده؛ به‌تنهایی اثبات رفع تحریم یا محدودیت نیست.")
    return "\n".join(lines)[:3900]


@owner_only
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"🧪 پنل کنترل تست شبکه\nدستگاه فعال: {DEVICE_NAME}\n\n"
        "از دکمه‌های زیر استفاده کن یا دستورها را بفرست.",
        reply_markup=_panel_keyboard(),
    )


@owner_only
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"🟢 عامل محلی فعال است\n📱 دستگاه: {DEVICE_NAME}\n"
        f"🌐 تعداد DNSها: {len(storage.dns_servers())}\n"
        f"🔗 تعداد سایت‌ها: {len(storage.sites())}"
    )


@owner_only
async def dns_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(_dns_text())


@owner_only
async def add_dns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.effective_message.reply_text("نمونه: /adddns 1.1.1.1 Cloudflare")
        return
    try:
        ip = str(ipaddress.ip_address(context.args[0]))
    except ValueError:
        await update.effective_message.reply_text("IP معتبر نیست.")
        return
    name = " ".join(context.args[1:]) or ip
    storage.add_dns(ip, name)
    await update.effective_message.reply_text(f"✅ DNS ذخیره شد\n{name} — {ip}")


@owner_only
async def del_dns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.effective_message.reply_text("نمونه: /deldns 1.1.1.1")
        return
    try:
        ip = str(ipaddress.ip_address(context.args[0]))
    except ValueError:
        await update.effective_message.reply_text("IP معتبر نیست.")
        return
    removed = storage.delete_dns(ip)
    await update.effective_message.reply_text("✅ DNS حذف شد." if removed else "این IP پیدا نشد.")


@owner_only
async def site_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(_sites_text())


@owner_only
async def add_site(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.effective_message.reply_text("نمونه: /addsite https://your-domain.example")
        return
    url = context.args[0]
    parsed = urlparse(url if "://" in url else "https://" + url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        await update.effective_message.reply_text("فقط دامنه یا URL معتبر http/https پذیرفته می‌شود.")
        return
    normalized = url if "://" in url else "https://" + url
    storage.add_site(normalized)
    await update.effective_message.reply_text(f"✅ سایت برای تست ثبت شد:\n{normalized}")


@owner_only
async def test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if _test_lock.locked():
        await update.effective_message.reply_text("⏳ یک تست دیگر در حال اجراست؛ کمی صبر کن.")
        return
    progress = await update.effective_message.reply_text(
        "⏳ تست از اینترنت همین گوشی شروع شد…\nلطفاً تا پایان تست منتظر بمان."
    )
    async with _test_lock:
        try:
            results = await asyncio.to_thread(run_test, DEVICE_NAME)
            report = _format_test_results(results)
        except Exception as exc:
            report = f"❌ اجرای تست ناموفق بود: {type(exc).__name__}: {exc}"[:3500]
    await progress.edit_text(report)


@owner_only
async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(_history_text())


@owner_only
async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    action = (query.data or "").split(":", 1)[-1]
    if action == "test":
        await test(update, context)
    elif action == "status":
        await status(update, context)
    elif action == "dns":
        await dns_list(update, context)
    elif action == "sites":
        await site_list(update, context)
    elif action == "history":
        await history(update, context)
    elif action == "help":
        await query.message.reply_text(
            "راهنما:\n"
            "/test اجرای تست\n/adddns IP [name] افزودن DNS\n"
            "/deldns IP حذف DNS\n/addsite domain ثبت دامنه\n"
            "/sites نمایش دامنه‌ها\n/history تاریخچه\n/panel نمایش پنل"
        )
    await query.message.reply_text("پنل کنترل", reply_markup=_panel_keyboard())


def build_application(token: str, proxy_url: str = "") -> Application:
    builder = Application.builder().token(token)
    if proxy_url:
        # Proxy only Telegram API traffic. The test engine uses the phone's
        # direct network sockets and does not inherit this HTTPX proxy.
        builder = builder.request(HTTPXRequest(
            proxy=proxy_url,
            connect_timeout=20,
            read_timeout=30,
            write_timeout=20,
            pool_timeout=10,
        )).get_updates_request(HTTPXRequest(
            proxy=proxy_url,
            connect_timeout=20,
            read_timeout=40,
            write_timeout=20,
            pool_timeout=10,
        ))
    app = builder.build()
    for command, handler in [
        ("start", start), ("panel", start), ("status", status), ("dns", dns_list),
        ("adddns", add_dns), ("deldns", del_dns), ("sites", site_list),
        ("addsite", add_site), ("test", test), ("history", history),
    ]:
        app.add_handler(CommandHandler(command, handler))
    app.add_handler(CallbackQueryHandler(menu_callback, pattern=r"^panel:"))
    return app
