from __future__ import annotations

import asyncio
import ipaddress
from urllib.parse import urlparse

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from . import storage
from .config import DEVICE_NAME, OWNER_ID
from .engine import run_test


def owner_only(fn):
    async def wrapped(update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        if not user or user.id != OWNER_ID:
            if update.effective_message:
                await update.effective_message.reply_text("⛔ دسترسی غیرمجاز.")
            return
        return await fn(update, context)
    return wrapped


@owner_only
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "🧪 پنل تست DNS محلی\n"
        "/test اجرای تست کامل\n/status وضعیت دستگاه\n/dns فهرست DNS\n"
        "/adddns IP [name] افزودن DNS\n/deldns IP حذف DNS\n"
        "/sites فهرست سایت‌ها\n/addsite URL افزودن سایت\n/history تاریخچه"
    )


@owner_only
async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(f"🟢 عامل فعال است\nدستگاه: {DEVICE_NAME}")


@owner_only
async def dns_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    lines = [f"• {name}: {ip}" for ip, name in storage.dns_servers()]
    await update.effective_message.reply_text("\n".join(lines) or "فهرست خالی است.")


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
    await update.effective_message.reply_text(f"DNS ذخیره شد: {name} — {ip}")


@owner_only
async def del_dns(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.effective_message.reply_text("نمونه: /deldns 1.1.1.1")
        return
    removed = storage.delete_dns(context.args[0])
    await update.effective_message.reply_text("حذف شد." if removed else "این IP پیدا نشد.")


@owner_only
async def site_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text("\n".join(storage.sites()) or "فهرست خالی است.")


@owner_only
async def add_site(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.effective_message.reply_text("نمونه: /addsite https://example.com")
        return
    url = context.args[0]
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        await update.effective_message.reply_text("فقط URL معتبر http/https پذیرفته می‌شود.")
        return
    storage.add_site(url)
    await update.effective_message.reply_text(f"سایت اضافه شد: {url}")


@owner_only
async def test(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = await update.effective_message.reply_text("⏳ تست محلی شروع شد؛ لطفاً منتظر بمان…")
    results = await asyncio.to_thread(run_test, DEVICE_NAME)
    good = sum(1 for r in results if r["success"])
    lines = [f"📊 نتیجه {DEVICE_NAME}: {good}/{len(results)} موفق"]
    for r in results[:18]:
        mark = "✅" if r["success"] else "❌"
        ms = f'{r["latency"]:.1f}ms' if isinstance(r["latency"], (float, int)) else "—"
        lines.append(f'{mark} {r["dns"]} / {r["protocol"]} / {r["domain"]}: {ms}\n{r["detail"]}')
    await message.edit_text("\n".join(lines)[:3900])


@owner_only
async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    rows = storage.recent_results()
    if not rows:
        await update.effective_message.reply_text("هنوز نتیجه‌ای ثبت نشده است.")
        return
    lines = [f'{r["created_at"][:19]} | {r["device"]} | {r["dns_name"]} {r["protocol"]} | {r["domain"]} | {"OK" if r["success"] else "FAIL"} | {r["latency_ms"] or "—"} ms' for r in rows]
    await update.effective_message.reply_text("\n".join(lines)[:3900])


def build_application(token: str) -> Application:
    app = Application.builder().token(token).build()
    for command, handler in [
        ("start", start), ("status", status), ("dns", dns_list), ("adddns", add_dns),
        ("deldns", del_dns), ("sites", site_list), ("addsite", add_site),
        ("test", test), ("history", history),
    ]:
        app.add_handler(CommandHandler(command, handler))
    return app
