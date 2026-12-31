# DNS WiFi Telegram Bot — Android / Termux

ربات مدیریت تست DNS و دسترسی سایت است. موتور تست روی گوشی اندرویدی و از اتصال عادی همان گوشی اجرا می‌شود؛ تلگرام فقط پنل کنترل و دریافت گزارش است.

## نصب روی Android / Termux

    pkg update && pkg upgrade -y
    pkg install python git -y
    git clone https://github.com/TheQuF/DNS-WiFi-Telegram-Bot.git
    cd DNS-WiFi-Telegram-Bot
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    nano .env
    python -m dnsbot

در فایل .env این مقادیر را وارد کنید:
- TELEGRAM_BOT_TOKEN: توکن BotFather؛ فقط در فایل محلی
- TELEGRAM_OWNER_ID: شناسه عددی مالک
- DEVICE_NAME: نام گوشی، مثلاً Android-Termux
- DATABASE_PATH: مسیر دیتابیس محلی
- TEST_TIMEOUT: مهلت هر تست به ثانیه
- TELEGRAM_PROXY_URL: اختیاری؛ پراکسی HTTP/HTTPS/SOCKS5 فقط برای ارتباط ربات با Telegram Bot API

برای اجرای مستقیم بدون پراکسی، TELEGRAM_PROXY_URL را خالی بگذارید. اگر از پراکسی استفاده می‌کنید، آدرس و پورت پراکسی محلی/مجاز خود را وارد کنید؛ برای SOCKS5 از پیشوند socks5:// استفاده کنید. پراکسی تلگرام نباید در مسیر تست DNS یا تست سایت استفاده شود.

## کنترل از تلگرام

- /start یا /panel: پنل دکمه‌ای
- /status: وضعیت عامل
- /test: اجرای تست
- /dns: فهرست DNSها
- /adddns IP [name]: افزودن DNS
- /deldns IP: حذف DNS
- /sites: فهرست سایت‌ها
- /addsite DOMAIN: افزودن دامنه یا URL
- /history: ده نتیجه آخر

## تفسیر نتایج

- زمان DNS بر حسب میلی‌ثانیه، زمان پاسخ پرس‌وجوی DNS است؛ پینگ شبکه نیست.
- پاسخ HTTP نشان می‌دهد اتصال وب تا دریافت پاسخ HTTP برقرار شده است؛ کدهای 403/404 نیز پاسخ HTTP هستند و به معنی دسترسی موفق به محتوای سایت نیستند.
- موفقیت DNS یا باز شدن سایت به‌تنهایی اثبات نمی‌کند که تحریم، فیلترینگ یا محدودیت حساب کاربری دور زده شده است.
- تست‌های نسخه فعلی شامل UDP/TCP و DoT هستند. DoH تا زمان تعریف endpoint اختصاصی برای هر سرویس‌دهنده عمداً در گزارش اجرا نمی‌شود؛ IP ساده DNS برای شناسایی endpoint مربوط به DoH کافی نیست. اندازه‌گیری مجزای TCP/TLS/TTFB و تست IPv6 نیز در مرحله بعد تکمیل می‌شود.
- اندازه‌گیری سرعت دانلود/آپلود هنوز در این نسخه پیاده‌سازی نشده است. برای عدد قابل اتکا باید endpoint تست سرعت مشخص و مجاز داشته باشیم؛ به‌ویژه آپلود نیازمند endpoint دریافت‌کننده است.

## امنیت

هرگز فایل .env، توکن تلگرام یا اطلاعات پراکسی خصوصی را در GitHub یا چت منتشر نکنید. اگر توکن افشا شد، آن را در BotFather باطل و جایگزین کنید.
