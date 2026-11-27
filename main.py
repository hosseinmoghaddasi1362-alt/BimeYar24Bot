
import os
import sqlite3
from datetime import datetime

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
    ConversationHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")
SELLER_USERNAME = "beecoin50"

DB = "orders.db"

NAME, PHONE, VEHICLE, YEAR, EXPIRY, BANK_TYPE, BANK_NUMBER, ACCOUNT_NAME = range(8)


def init_db():
    with sqlite3.connect(DB) as con:
        con.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id INTEGER,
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
            cashback REAL DEFAULT 0,
            status TEXT DEFAULT 'در انتظار پورسانت',
            created TEXT
        )
        """)


def menu():
    return ReplyKeyboardMarkup(
        [["ثبت سفارش بیمه شخص ثالث"], ["تماس با فروشنده"]],
        resize_keyboard=True
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "سلام! به بیمه‌یار ۲۴ خوش آمدید 🌹\n\n"
        "برای ثبت درخواست بیمه شخص ثالث، دکمه زیر را بزنید.",
        reply_markup=menu()
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"شناسه تلگرام شما:\n{update.effective_chat.id}"
    )


async def contact(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "برای ارتباط مستقیم با فروشنده روی لینک زیر بزنید:",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "تماس با فروشنده",
                url=f"https://t.me/{SELLER_USERNAME}"
            )
        ]])
    )


async def begin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "برای ثبت سفارش، لطفاً نام و نام خانوادگی خود را وارد کنید.\n\n"
        "برای لغو هر زمان /cancel را بفرستید."
    )
    return NAME


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["name"] = update.message.text.strip()
    await update.message.reply_text("شماره موبایل خود را وارد کنید:")
    return PHONE


async def get_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = update.message.text.strip()
    if len(phone) < 10:
        await update.message.reply_text("شماره موبایل معتبر وارد کنید:")
        return PHONE

    context.user_data["phone"] = phone
    await update.message.reply_text("نوع خودرو را وارد کنید:")
    return VEHICLE


async def get_vehicle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["vehicle"] = update.message.text.strip()
    await update.message.reply_text("سال ساخت خودرو را وارد کنید:")
    return YEAR


async def get_year(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["year"] = update.message.text.strip()
    await update.message.reply_text(
        "تاریخ انقضای بیمه‌نامه قبلی را وارد کنید.\n"
        "اگر بیمه قبلی ندارید، بنویسید: ندارم"
    )
    return EXPIRY


async def get_expiry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["expiry"] = update.message.text.strip()

    keyboard = ReplyKeyboardMarkup(
        [["شماره کارت", "شماره شبا"]],
        resize_keyboard=True,
        one_time_keyboard=True
    )
    await update.message.reply_text(
        "برای دریافت پاداش احتمالی، روش واریز را انتخاب کنید.\n"
        "اطلاعات بانکی فقط برای واریز پاداش استفاده می‌شود.\n"
        "رمز کارت، CVV2 و تاریخ انقضا را ارسال نکنید.",
        reply_markup=keyboard
    )
    return BANK_TYPE


async def get_bank_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    choice = update.message.text.strip()
    if choice not in ["شماره کارت", "شماره شبا"]:
        await update.message.reply_text("یکی از دو گزینه را انتخاب کنید.")
        return BANK_TYPE

    context.user_data["bank_type"] = choice
    await update.message.reply_text(
        "شماره کارت ۱۶ رقمی یا شماره شبای خود را وارد کنید:"
    )
    return BANK_NUMBER


async def get_bank_number(update: Update, context: ContextTypes.DEFAULT_TYPE):
    number = update.message.text.strip().replace(" ", "")
    if context.user_data["bank_type"] == "شماره کارت":
        if not number.isdigit() or len(number) != 16:
            await update.message.reply_text("شماره کارت باید ۱۶ رقم باشد:")
            return BANK_NUMBER
    else:
        if not number.upper().startswith("IR") or len(number) != 26:
            await update.message.reply_text(
                "شماره شبا باید با IR شروع شود و ۲۶ کاراکتر باشد:"
            )
            return BANK_NUMBER

    context.user_data["bank_number"] = number.upper()
    await update.message.reply_text("نام صاحب حساب را وارد کنید:")
    return ACCOUNT_NAME


async def finish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["account_name"] = update.message.text.strip()
    d = context.user_data

    with sqlite3.connect(DB) as con:
        cur = con.execute("""
        INSERT INTO orders (
            customer_id, name, phone, vehicle, year, expiry,
            bank_type, bank_number, account_name, created
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            update.effective_user.id,
            d["name"], d["phone"], d["vehicle"], d["year"],
            d["expiry"], d["bank_type"], d["bank_number"],
            d["account_name"], datetime.now().isoformat()
        ))
        order_id = cur.lastrowid

    message = (
        f"🆕 سفارش جدید بیمه\n\n"
        f"شماره سفارش: {order_id}\n"
        f"نام: {d['name']}\n"
        f"موبایل: {d['phone']}\n"
        f"خودرو: {d['vehicle']}\n"
        f"سال ساخت: {d['year']}\n"
        f"انقضای بیمه قبلی: {d['expiry']}\n"
        f"روش واریز: {d['bank_type']}\n"
        f"شماره حساب: {d['bank_number']}\n"
        f"صاحب حساب: {d['account_name']}\n\n"
        f"پاداش پیش‌فرض: ۲۵٪ پورسانت واقعی\n"
        f"وضعیت: در انتظار پورسانت"
    )

    try:
        await context.bot.send_message(
            chat_id=int(ADMIN_CHAT_ID),
            text=message
        )
    except Exception:
        await update.message.reply_text(
            "سفارش ثبت شد، اما ارسال آن برای فروشنده با خطا روبه‌رو شد. "
            "لطفاً با فروشنده تماس بگیرید."
        )
        return ConversationHandler.END

    await update.message.reply_text(
        f"✅ درخواست شما با موفقیت ثبت شد.\n"
        f"شماره پیگیری: {order_id}\n\n"
        "پس از بررسی و اعلام قیمت، با شما تماس گرفته می‌شود.\n"
        "پاداش احتمالی پس از دریافت پورسانت واقعی محاسبه و پرداخت می‌شود.",
        reply_markup=menu()
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "ثبت سفارش لغو شد.",
        reply_markup=menu()
    )
    return ConversationHandler.END


def is_admin(update):
    return ADMIN_CHAT_ID and str(update.effective_chat.id) == str(ADMIN_CHAT_ID)


async def orders(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    with sqlite3.connect(DB) as con:
        rows = con.execute("""
        SELECT id, name, phone, commission, rate, cashback, status
        FROM orders ORDER BY id DESC LIMIT 20
        """).fetchall()

    if not rows:
        await update.message.reply_text("هنوز سفارشی ثبت نشده است.")
        return

    result = "📋 آخرین سفارش‌ها:\n\n"
    for r in rows:
        result += (
            f"شماره: {r[0]} | {r[1]}\n"
            f"موبایل: {r[2]}\n"
            f"پورسانت: {r[3]:,.0f} تومان\n"
            f"درصد پاداش: {r[4]}٪\n"
            f"پاداش: {r[5]:,.0f} تومان\n"
            f"وضعیت: {r[6]}\n\n"
        )

    await update.message.reply_text(result)


async def setcommission(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if len(context.args) != 2:
        await update.message.reply_text(
            "فرمت:\n/setcommission شماره_سفارش مبلغ_پورسانت\n"
            "مثال: /setcommission 1 1000000"
        )
        return

    try:
        order_id = int(context.args[0])
        commission = float(context.args[1])
        if commission < 0:
            raise ValueError()
    except ValueError:
        await update.message.reply_text("مبلغ یا شماره سفارش معتبر نیست.")
        return

    with sqlite3.connect(DB) as con:
        row = con.execute(
            "SELECT rate FROM orders WHERE id=?", (order_id,)
        ).fetchone()

        if not row:
            await update.message.reply_text("سفارش پیدا نشد.")
            return

        cashback = commission * row[0] / 100
        con.execute("""
        UPDATE orders SET commission=?, cashback=?,
        status='آماده پرداخت پاداش' WHERE id=?
        """, (commission, cashback, order_id))

    await update.message.reply_text(
        f"پورسانت ثبت شد.\n"
        f"پورسانت واقعی: {commission:,.0f} تومان\n"
        f"پاداش مشتری با نرخ {row[0]}٪: {cashback:,.0f} تومان\n\n"
        f"برای ثبت واریز:\n/paid {order_id}"
    )


async def setrate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if len(context.args) != 2:
        await update.message.reply_text(
            "فرمت:\n/setrate شماره_سفارش درصد\n"
            "مثال: /setrate 1 30"
        )
        return

    try:
        order_id = int(context.args[0])
        rate = float(context.args[1])
        if rate < 20 or rate > 30:
            raise ValueError()
    except ValueError:
        await update.message.reply_text("درصد باید بین ۲۰ تا ۳۰ باشد.")
        return

    with sqlite3.connect(DB) as con:
        row = con.execute(
            "SELECT commission FROM orders WHERE id=?", (order_id,)
        ).fetchone()

        if not row:
            await update.message.reply_text("سفارش پیدا نشد.")
            return

        cashback = row[0] * rate / 100
        status = "آماده پرداخت پاداش" if row[0] > 0 else "در انتظار پورسانت"

        con.execute("""
        UPDATE orders SET rate=?, cashback=?, status=? WHERE id=?
        """, (rate, cashback, status, order_id))

    await update.message.reply_text(
        f"درصد پاداش به {rate}٪ تغییر کرد.\n"
        f"مبلغ پاداش فعلی: {cashback:,.0f} تومان"
    )


async def paid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return

    if len(context.args) != 1:
        await update.message.reply_text("فرمت: /paid شماره_سفارش")
        return

    try:
        order_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("شماره سفارش معتبر نیست.")
        return

    with sqlite3.connect(DB) as con:
        row = con.execute(
            "SELECT customer_id, cashback, status FROM orders WHERE id=?",
            (order_id,)
        ).fetchone()

        if not row:
            await update.message.reply_text("سفارش پیدا نشد.")
            return

        if row[2] == "در انتظار پورسانت":
            await update.message.reply_text(
                "ابتدا پورسانت واقعی را با دستور /setcommission ثبت کنید."
            )
            return

        con.execute(
            "UPDATE orders SET status='پرداخت شد' WHERE id=?",
            (order_id,)
        )

    await update.message.reply_text(
        f"✅ سفارش {order_id} به عنوان پرداخت‌شده ثبت شد.\n"
        f"مبلغ پاداش: {row[1]:,.0f} تومان"
    )

    try:
        await context.bot.send_message(
            chat_id=row[0],
            text=f"🎉 پاداش سفارش شماره {order_id} پرداخت شد."
        )
    except Exception:
        pass


def main():
    if not BOT_TOKEN or not ADMIN_CHAT_ID:
        raise RuntimeError(
            "BOT_TOKEN و ADMIN_CHAT_ID باید در تنظیمات محیطی Render ثبت شوند."
        )

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    conversation = ConversationHandler(
        entry_points=[
            MessageHandler(
                filters.Regex("^ثبت سفارش بیمه شخص ثالث$"), begin
            )
        ],
        states={
            NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_name)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_phone)],
            VEHICLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_vehicle)],
            YEAR: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_year)],
            EXPIRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_expiry)],
            BANK_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_bank_type)],
            BANK_NUMBER: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_bank_number)],
            ACCOUNT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, finish)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("orders", orders))
    app.add_handler(CommandHandler("setcommission", setcommission))
    app.add_handler(CommandHandler("setrate", setrate))
    app.add_handler(CommandHandler("paid", paid))
    app.add_handler(
        MessageHandler(filters.Regex("^تماس با فروشنده$"), contact)
    )
    app.add_handler(conversation)

    print("BimeYar24Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
