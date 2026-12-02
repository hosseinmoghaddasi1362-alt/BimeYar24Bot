
import os
import logging

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing.")

if ADMIN_CHAT_ID:
    ADMIN_CHAT_ID = int(ADMIN_CHAT_ID)

AZKI_URL = "https://www.azki.com/"
REFERRAL_CODE = "bim7pi28"

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🛒 خرید بیمه از ازکی"],
        ["🎁 کد معرف من"],
        ["ℹ️ راهنمای خرید"],
    ],
    resize_keyboard=True,
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    await update.message.reply_text(
        "سلام 👋\n\n"
        "به بیمه‌یار ۲۴ خوش آمدید.\n\n"
        "🎁 با کد معرف بیمه‌یار ۲۴ از ازکی خرید کنید "
        "و در صورت واجد شرایط بودن، تخفیف خرید اول دریافت کنید.\n\n"
        "برای شروع یکی از گزینه‌های زیر را انتخاب کنید:",
        reply_markup=MAIN_KEYBOARD,
    )


async def buy_azki(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "ورود به سایت اصلی ازکی",
                url=AZKI_URL
            )
        ]
    ])

    await update.message.reply_text(
        "🛒 برای مقایسه و خرید انواع بیمه وارد سایت ازکی شوید.\n\n"
        "⚠️ قبل از پرداخت، کد معرف زیر را در قسمت مربوط به کد معرف وارد و اعمال کنید:\n\n"
        f"{REFERRAL_CODE}\n\n"
        "پس از اعمال کد، تخفیف قابل نمایش را بررسی کنید.",
        reply_markup=keyboard,
    )


async def show_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎁 کد معرف اختصاصی بیمه‌یار ۲۴:\n\n"
        f"{REFERRAL_CODE}\n\n"
        "کد را کپی کنید و هنگام خرید اول در ازکی وارد کنید."
    )


async def guide(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 راهنمای خرید با کد معرف:\n\n"
        "۱. وارد سایت ازکی شوید.\n"
        "۲. بیمه موردنظر خود را انتخاب کنید.\n"
        "۳. شرکت‌های بیمه را مقایسه کنید.\n"
        "۴. کد معرف بیمه‌یار ۲۴ را وارد کنید:\n\n"
        f"{REFERRAL_CODE}\n\n"
        "۵. تخفیف نمایش‌داده‌شده را بررسی کنید.\n"
        "۶. خرید را مستقیماً در ازکی تکمیل کنید.\n\n"
        "توجه: ثبت پاداش معرف تابع شرایط و تأیید سامانه ازکی است."
    )


async def admin_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not ADMIN_CHAT_ID:
        return

    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    await update.message.reply_text(
        "✅ ربات بیمه‌یار ۲۴ فعال است.\n\n"
        f"کد معرف: {REFERRAL_CODE}\n"
        f"لینک سایت ازکی: {AZKI_URL}\n\n"
        "مدل فعالیت: معرفی مشتری به سایت ازکی"
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message.text.strip()

    if message == "🛒 خرید بیمه از ازکی":
        await buy_azki(update, context)

    elif message == "🎁 کد معرف من":
        await show_code(update, context)

    elif message == "ℹ️ راهنمای خرید":
        await guide(update, context)

    else:
        await update.message.reply_text(
            "لطفاً یکی از گزینه‌های منو را انتخاب کنید.",
            reply_markup=MAIN_KEYBOARD,
        )


def main():
    port = int(os.environ.get("PORT", "10000"))
    render_url = os.environ.get("RENDER_EXTERNAL_URL")

    if not render_url:
        raise RuntimeError("RENDER_EXTERNAL_URL is missing.")

    webhook_url = f"{render_url.rstrip('/')}/{BOT_TOKEN}"

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("status", admin_status))
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    logger.info("Starting BimeYar24Bot webhook on port %s", port)

    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=BOT_TOKEN,
        webhook_url=webhook_url,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
