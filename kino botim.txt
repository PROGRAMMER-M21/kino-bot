import sqlite3
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

TOKEN = "8924020099:AAHlZgCTXOPh2NmdFsDITieVyQgPJLOj_jE"
ADMIN_ID = 8469495702

conn = sqlite3.connect("kino.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS movies (
    code TEXT PRIMARY KEY,
    file_id TEXT NOT NULL,
    caption TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS channels (
    channel TEXT PRIMARY KEY
)
""")
conn.commit()

MOVIE_CODE, MOVIE_FILE, MOVIE_CAPTION = range(3)


def get_channels() -> list[str]:
    cursor.execute("SELECT channel FROM channels")
    return [row[0] for row in cursor.fetchall()]


async def check_subscription(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    channels = get_channels()
    if not channels:
        return True

    for channel in channels:
        try:
            member = await context.bot.get_chat_member(chat_id=channel, user_id=user_id)
            if member.status in ("left", "kicked"):
                return False
        except Exception:
            return False
    return True


def subscription_keyboard() -> InlineKeyboardMarkup:
    keyboard = []
    for ch in get_channels():
        if ch.startswith("@"):
            url = f"https://t.me/{ch[1:]}"
        elif ch.startswith("http"):
            url = ch
        else:
            url = f"https://t.me/{ch}"

        keyboard.append([InlineKeyboardButton(text=ch, url=url)])

    keyboard.append([InlineKeyboardButton(text="Tekshirish", callback_data="check_sub")])
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not await check_subscription(context, user_id):
        await update.message.reply_text(
            "Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:",
            reply_markup=subscription_keyboard(),
        )
        return

    await update.message.reply_text("Assalomu alaykum! Kino kodini yuboring.")


async def check_subscription_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if not query or not query.from_user:
        return

    user_id = query.from_user.id
    if await check_subscription(context, user_id):
        await query.answer("Obuna tasdiqlandi!")
        if query.message:
            await query.message.edit_text("Obuna tasdiqlandi. Endi kino kodini yuboring.")
    else:
        await query.answer("Hali barcha kanallarga obuna bo'lmadingiz!", show_alert=True)


async def add_channel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if update.effective_user.id != ADMIN_ID:
        return

    if not context.args:
        await update.message.reply_text("Foydalanish: /add @kanal")
        return

    channel = context.args[0].strip()
    cursor.execute("INSERT OR IGNORE INTO channels (channel) VALUES (?)", (channel,))
    conn.commit()
    await update.message.reply_text(f"Kanal qo'shildi: {channel}")


async def delete_channel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if update.effective_user.id != ADMIN_ID:
        return

    if not context.args:
        await update.message.reply_text("Foydalanish: /del @kanal")
        return

    channel = context.args[0].strip()
    cursor.execute("DELETE FROM channels WHERE channel = ?", (channel,))
    conn.commit()
    await update.message.reply_text(f"Kanal o'chirildi: {channel}")


async def list_channels(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    if update.effective_user.id != ADMIN_ID:
        return

    channels = get_channels()
    if not channels:
        await update.message.reply_text("Majburiy kanallar ro'yxati bo'sh.")
        return

    text = "Majburiy kanallar:\n" + "\n".join(f"- {ch}" for ch in channels)
    await update.message.reply_text(text)


async def admin_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.effective_user:
        return ConversationHandler.END

    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Siz admin emassiz.")
        return ConversationHandler.END

    await update.message.reply_text("Yangi kino kodini kiriting:")
    return MOVIE_CODE


async def admin_code(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or not update.message.text or context.user_data is None:
        return MOVIE_CODE

    context.user_data["code"] = update.message.text.strip()
    await update.message.reply_text("Endi kino videosini yuboring:")
    return MOVIE_FILE


async def admin_file(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or context.user_data is None:
        return MOVIE_FILE

    if not update.message.video:
        await update.message.reply_text("Iltimos, faqat video yuboring.")
        return MOVIE_FILE

    context.user_data["file_id"] = update.message.video.file_id
    await update.message.reply_text("Kino tavsifini (caption) kiriting:")
    return MOVIE_CAPTION


async def admin_caption(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if not update.message or context.user_data is None:
        return ConversationHandler.END

    code = context.user_data.get("code")
    file_id = context.user_data.get("file_id")
    caption = update.message.text or ""

    cursor.execute(
        "INSERT OR REPLACE INTO movies (code, file_id, caption) VALUES (?, ?, ?)",
        (code, file_id, caption),
    )
    conn.commit()
    context.user_data.clear()

    await update.message.reply_text(f"Kino saqlandi! Kod: {code}")
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if context.user_data is not None:
        context.user_data.clear()
    if update.message:
        await update.message.reply_text("Jarayon bekor qilindi.")
    return ConversationHandler.END


async def get_movie(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.message.text:
        return

    user_id = update.effective_user.id
    if not await check_subscription(context, user_id):
        await update.message.reply_text(
            "Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling:",
            reply_markup=subscription_keyboard(),
        )
        return

    code = update.message.text.strip()
    cursor.execute("SELECT file_id, caption FROM movies WHERE code = ?", (code,))
    result = cursor.fetchone()

    if result:
        file_id, caption = result
        await update.message.reply_video(video=file_id, caption=caption)
    else:
        await update.message.reply_text("Bunday kodli kino topilmadi.")


def main() -> None:
    app = Application.builder().token(TOKEN).build()

    admin_conv = ConversationHandler(
        entry_points=[CommandHandler("admin", admin_start)],
        states={
            MOVIE_CODE: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_code)],
            MOVIE_FILE: [MessageHandler(filters.VIDEO, admin_file)],
            MOVIE_CAPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, admin_caption)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_channel))
    app.add_handler(CommandHandler("del", delete_channel))
    app.add_handler(CommandHandler("list", list_channels))
    app.add_handler(admin_conv)
    app.add_handler(CallbackQueryHandler(check_subscription_callback, pattern="^check_sub$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, get_movie))

    print("Bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()