import os
import sqlite3
import logging
from datetime import datetime

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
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

if not BOT_TOKEN or not ADMIN_CHAT_ID:
    raise RuntimeError("BOT_TOKEN or ADMIN_CHAT_ID is missing.")

ADMIN_CHAT_ID = int(ADMIN_CHAT_ID)

DB_NAME = "orders.db"

NAME, PHONE, VEHICLE, YEAR, EXPIRY, BANK_TYPE, BANK_NUMBER, ACCOUNT_NAME = range(8)


def db():
    return sqlite3.connect(DB_NAME)


def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                phone TEXT,
                vehicle TEXT,
                year TEXT,
                expiry TEXT,
                bank_type TEXT,
                bank_number TEXT,
                account_name TEXT,
                commission REAL DEFAULT 0,
                rate REAL DEFAULT 25,
                reward REAL DEFAULT 0,
                status TEXT DEFAULT 'در انتظار',
                created_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('commission', '0')"
        )
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('rate', '25')"
        )


def get_setting(key):
    with db() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
    return float(row[0]) if row else 0


def set_setting(key, value):
    with db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, str(value)),
        )


def is_admin(update):
    return update.effective_chat and update.effective_chat.id == ADMIN_CHAT_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "سلام 👋\n"
        "به بیمه‌یار ۲۴ خوش آمدید.\n\n"
        "برای ثبت درخواست بیمه شخص ثالث، لطفاً نام و نام خانوادگی خود را وارد کنید.\n\n"
        "برای لغو ثبت سفارش در هر مرحله /cancel را بزنید."
    )
    return NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["name"] = update.message.text.strip()
    await update.message.reply_text("شماره موبایل خود را وارد کنید:")
    return PHONE


async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = update.message.text.strip().replace(" ", "").replace("-", "")
    if not phone.isdigit() or len(phone) < 10 or len(phone) > 13:
        await update.message.reply_text("شماره موبایل معتبر نیست. دوباره وارد کنید:")
        return PHONE

    context.user_data["phone"] = phone
    keyboard = [["پراید", "پژو ۲۰۶"], ["پژو ۴۰۵", "سمند"], ["دنا", "سایر"]]
    await update.message.reply_text(
        "نوع خودرو را انتخاب کنید یا نام آن را بنویسید:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True, one_time_keyboard=True
        ),
    )
    return VEHICLE


async def get_vehicle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["vehicle"] = update.message.text.strip()
    await update.message.reply_text("سال ساخت خودرو را وارد کنید:")
    return YEAR


async def get_year(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["year"] = update.message.text.strip()
    await update.message.reply_text(
        "تاریخ انقضای بیمه‌نامه قبلی را وارد کنید.\n"
        "مثلاً: ۱۴۰۵/۰۹/۲۰\n"
        "اگر بیمه ندارید بنویسید: ندارم"
    )
    return EXPIRY


async def get_expiry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["expiry"] = update.message.text.strip()

    keyboard = [["شماره کارت بانکی", "شماره شبا"]]
    await update.message.reply_text(
        "برای دریافت پاداش خرید، روش دریافت وجه را انتخاب کنید:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard, resize_keyboard=True, one_time_keyboard=True
        ),
    )
    return BANK_TYPE


async def get_bank_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    choice = update.message.text.strip()

    if choice not in ["شماره کارت بانکی", "شماره شبا"]:
        await update.message.reply_text(
            "لطفاً یکی از دو گزینه «شماره کارت بانکی» یا «شماره شبا» را انتخاب کنید."
        )
        return BANK_TYPE

    context.user_data["bank_type"] = choice
    await update.message.reply_text(
        "شماره کارت ۱۶ رقمی یا شماره شبای خود را وارد کنید:"
    )
    return BANK_NUMBER


async def get_bank_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    number = update.message.text.strip().replace(" ", "").replace("-", "")

    if not number.isalnum() or len(number) < 16 or len(number) > 26:
        await update.message.reply_text(
            "شماره واردشده معتبر به نظر نمی‌رسد. دوباره وارد کنید:"
        )
        return BANK_NUMBER

    context.user_data["bank_number"] = number
    await update.message.reply_text("نام صاحب حساب را وارد کنید:")
    return ACCOUNT_NAME


async def get_account_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["account_name"] = update.message.text.strip()

    commission = get_setting("commission")
    rate = get_setting("rate")
    reward = commission * rate / 100

    d = context.user_data

    with db() as conn:
        cursor = conn.execute("""
            INSERT INTO orders (
                name, phone, vehicle, year, expiry,
                bank_type, bank_number, account_name,
                commission, rate, reward, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            d["name"],
            d["phone"],
            d["vehicle"],
            d["year"],
            d["expiry"],
            d["bank_type"],
            d["bank_number"],
            d["account_name"],
            commission,
            rate,
            reward,
            "در انتظار",
            datetime.now().strftime("%Y-%m-%d %H:%M"),
        ))
        order_id = cursor.lastrowid

    admin_text = (
        f"🆕 سفارش جدید بیمه‌یار ۲۴\n\n"
        f"شماره سفارش: {order_id}\n"
        f"نام: {d['name']}\n"
        f"موبایل: {d['phone']}\n"
        f"خودرو: {d['vehicle']}\n"
        f"سال ساخت: {d['year']}\n"
        f"انقضای بیمه: {d['expiry']}\n\n"
        f"نوع حساب: {d['bank_type']}\n"
        f"شماره حساب: {d['bank_number']}\n"
        f"صاحب حساب: {d['account_name']}\n\n"
        f"کارمزد ثبت‌شده: {commission:,.0f} تومان\n"
        f"درصد پاداش مشتری: {rate:g}%\n"
        f"پاداش محاسبه‌شده: {reward:,.0f} تومان\n"
        f"وضعیت: در انتظار"
    )

    try:
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=admin_text
        )
    except Exception:
        logger.exception("Could not send order to admin.")

    await update.message.reply_text(
        f"✅ درخواست شما با موفقیت ثبت شد.\n\n"
        f"شماره سفارش: {order_id}\n\n"
        f"کارشناس بیمه‌یار ۲۴ برای پیگیری با شما تماس می‌گیرد.\n"
        f"پس از نهایی شدن خرید، پاداش شما طبق شرایط اعلام‌شده پرداخت می‌شود.\n\n"
        f"از اعتماد شما سپاسگزاریم 🌹",
        reply_markup=ReplyKeyboardMarkup(
            [["/start"]], resize_keyboard=True
        ),
    )

    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "ثبت سفارش لغو شد.\nبرای شروع مجدد /start را بزنید."
    )
    return ConversationHandler.END


async def orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    with db() as conn:
        rows = conn.execute("""
            SELECT id, name, phone, vehicle, reward, status, created_at
            FROM orders ORDER BY id DESC LIMIT 20
        """).fetchall()

    if not rows:
        await update.message.reply_text("هنوز سفارشی ثبت نشده است.")
        return

    result = "📋 آخرین سفارش‌ها:\n\n"
    for row in rows:
        result += (
            f"شماره: {row[0]}\n"
            f"نام: {row[1]}\n"
            f"موبایل: {row[2]}\n"
            f"خودرو: {row[3]}\n"
            f"پاداش: {row[4]:,.0f} تومان\n"
            f"وضعیت: {row[5]}\n"
            f"تاریخ: {row[6]}\n"
            f"------------------\n"
        )

    await update.message.reply_text(result)


async def setcommission(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if not context.args:
        await update.message.reply_text(
            "روش استفاده:\n/setcommission 1000000\n\n"
            "مبلغ کارمزد خودت را به تومان وارد کن."
        )
        return

    try:
        amount = float(context.args[0].replace(",", ""))
        if amount < 0:
            raise ValueError
        set_setting("commission", amount)
        await update.message.reply_text(
            f"✅ کارمزد پایه روی {amount:,.0f} تومان تنظیم شد."
        )
    except ValueError:
        await update.message.reply_text("مبلغ واردشده معتبر نیست.")


async def setrate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if not context.args:
        await update.message.reply_text(
            "روش استفاده:\n/setrate 25\n\n"
            "درصد پاداش باید بین ۲۰ تا ۳۰ باشد."
        )
        return

    try:
        rate = float(context.args[0])
        if rate < 20 or rate > 30:
            raise ValueError
        set_setting("rate", rate)
        await update.message.reply_text(
            f"✅ درصد پاداش مشتری روی {rate:g}% تنظیم شد."
        )
    except ValueError:
        await update.message.reply_text(
            "درصد معتبر نیست. فقط عددی بین ۲۰ تا ۳۰ وارد کنید."
        )


async def paid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if not context.args:
        await update.message.reply_text(
            "روش استفاده:\n/paid 12\n\n"
            "به‌جای ۱۲، شماره سفارش را وارد کنید."
        )
        return

    try:
        order_id = int(context.args[0])
        with db() as conn:
            cursor = conn.execute(
                "UPDATE orders SET status = 'پاداش پرداخت شد' WHERE id = ?",
                (order_id,)
            )
            changed = cursor.rowcount

        if changed:
            await update.message.reply_text(
                f"✅ سفارش شماره {order_id} به‌عنوان پرداخت‌شده ثبت شد."
            )
        else:
            await update.message.reply_text("سفارشی با این شماره پیدا نشد.")
    except ValueError:
        await update.message.reply_text("شماره سفارش معتبر نیست.")


async def admin_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    await update.message.reply_text(
        "دستورات مدیریتی بیمه‌یار ۲۴:\n\n"
        "/orders - مشاهده سفارش‌ها\n"
        "/setcommission 1000000 - تنظیم مبلغ کارمزد به تومان\n"
        "/setrate 25 - تنظیم درصد پاداش بین ۲۰ تا ۳۰\n"
        "/paid 12 - ثبت پرداخت پاداش سفارش شماره ۱۲"
    )


def main():
    init_db()

    port = int(os.environ.get("PORT", "10000"))
    render_url = os.environ.get("RENDER_EXTERNAL_URL")

    if not render_url:
        raise RuntimeError("RENDER_EXTERNAL_URL is missing.")

    webhook_url = f"{render_url.rstrip('/')}/{BOT_TOKEN}"

    app = Application.builder().token(BOT_TOKEN).build()

    conversation = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            VEHICLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_vehicle)],
            YEAR: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_year)],
            EXPIRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_expiry)],
            BANK_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_bank_type)],
            BANK_NUMBER: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_bank_number)],
            ACCOUNT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_account_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conversation)
    app.add_handler(CommandHandler("orders", orders))
    app.add_handler(CommandHandler("setcommission", setcommission))
    app.add_handler(CommandHandler("setrate", setrate))
    app.add_handler(CommandHandler("paid", paid))
    app.add_handler(CommandHandler("helpadmin", admin_help))

    logger.info("Starting webhook on port %s", port)

    app.run_webhook(
        listen="0.0.0.0",
        port=port,
        url_path=BOT_TOKEN,
        webhook_url=webhook_url,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
