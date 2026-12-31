# DNS WiFi Telegram Bot

ربات مدیریت و اجرای تست DNS از داخل شبکهٔ واقعی دستگاه؛ موتور تست روی Windows یا Android/Termux اجرا می‌شود و تلگرام فقط پنل کنترل و دریافت گزارش است.

## امکانات نسخهٔ اولیه
- اجرای محلی روی Windows و Android با Termux
- کنترل از تلگرام با محدودسازی به شناسهٔ عددی مالک
- تست DNS از طریق UDP و TCP با اندازه‌گیری زمان پاسخ
- بررسی اتصال TCP و TLS/HTTPS به سایت‌ها با IP به‌دست‌آمده از DNS انتخابی
- ثبت تاریخچهٔ محلی در SQLite و گزارش متنی
- پشتیبانی پایه از DNS over HTTPS (DoH)
- نام‌گذاری دستگاه برای تفکیک نتایج

> تست محلی به این معناست که درخواست‌ها از اینترنت همان دستگاه عبور می‌کنند. دستگاه باید روشن و برنامه در حال اجرا باشد. نتیجهٔ تست اتصال، تضمین‌کنندهٔ دسترسی پایدار یا عبور از محدودیت‌های شبکه نیست.

## نصب روی Windows
1. Python 3.11 یا جدیدتر نصب کنید.
2. در پوشهٔ پروژه:
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
3. در فایل `.env` مقدار `TELEGRAM_BOT_TOKEN`، `TELEGRAM_OWNER_ID` و `DEVICE_NAME` را تنظیم کنید.
4. اجرا: `python -m dnsbot`

## نصب روی Android / Termux
```bash
pkg update && pkg install python
pip install -r requirements.txt
cp .env.example .env
nano .env
python -m dnsbot
```

## تنظیمات
- `TELEGRAM_BOT_TOKEN`: توکن BotFather؛ فقط در فایل محلی .env
- `TELEGRAM_OWNER_ID`: شناسهٔ عددی تلگرام مالک
- `DEVICE_NAME`: نام قابل‌نمایش دستگاه
- `DATABASE_PATH`: مسیر SQLite (پیش‌فرض data/results.db)
- `TEST_TIMEOUT`: مهلت هر تست به ثانیه

## دستورات تلگرام
- `/start` نمایش پنل
- `/status` وضعیت عامل
- `/test` اجرای تست روی دستگاه جاری
- `/dns` نمایش DNSهای پیکربندی‌شده
- `/adddns IP [نام]` افزودن DNS
- `/deldns IP` حذف DNS
- `/sites` نمایش سایت‌های آزمایشی
- `/addsite URL` افزودن سایت
- `/history` آخرین نتایج ذخیره‌شده

## نکات امنیتی
هرگز فایل `.env` یا توکن تلگرام را commit نکنید. این پروژه برای تست شبکه‌هایی است که مجاز به بررسی آن‌ها هستید.
