from email import message
from logging import Filter

import update
from telegram import (
    InlineKeyboardButton,
    InaccessibleMessage,
    InlineKeyboardMarkup,
    Update,
)
from telegram.ext import (
    Updater,
    CommandHandler,
    MessageHandler,
    filters,
    CallbackContext,
    ConversationHandler,
    CallbackQueryHandler,
)
import sqlite3

TOKEN = '8924020099:AAHlZgCTXOPh2NmdFsDITieVyQgPJLOj_jE'
ADMIN_ID=8469495702

db = sqlite3.connect('kino.db', check_same_thread=False)
cursor=db.cursor()

cursor.execute("""
CREATE TBLE IF NOT EXISTS kino (
  code TEXT PRIMARY KEY,
  file_id TEXT,
  cation TEXT    

)

""")

cursor.execute("""
CREATE TBLE IF NOT EXISTS channels (
    channels TEXT PRIMARY KEY
)
""")


db.commit()

MOVIE_CODE, MOVIE_FILE, MOVIE_CAPTION = range(3)

def get_channels():
    cursor.execute("SELECT channel FROM channels")
    return [i[0] for i in cursor.fetchall()]

def check_subscription(bot,user_id):
    channels=get_channels()

    if not channels:
        return True

    for channel in channels:
        try:
            member = bot.get_chat_member(channel,user_id)
            if member.status in ['left','kicked']:
               return False
        except:
              return False
    return True

def subscription_keyboard():
    keyboard = []

    for ch in get_channels():
        if ch.startwith("@"):
           url = f"https://t.me/{ch[1:]}"
        else:
             url = ch

        keyboard.append([
          InlineKeyboardButton("{ch}",  url=url)
        ])
    keyboard.append([
       InlineKeyboardButton("check",callback_data='check_sub')
     ])

    return InlineKeyboardMarkup(keyboard)





def start(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id

    if not check_subscription(context, user_id):
       update.message.reply_text("foydalanish uchun ss kr",reply_markup=subscription_keyboard())
       return

    update.message.reply_text('assalomu alaykuk\n')

def get_movie(update: Update, context: CallbackContext):
    user_id = update.message.from_user.id

    if not check_subscription(context, user_id):
        update.message.reply_text(
            "foydalanish uchun ss kr",
            reply_markup=subscription_keyboard()
        )
        return

    code = update.message.text.strip()
    cursor.execute("SELECT file_id,caption FROM movies WHERE code = ?",(code,))
    result = cursor.fetchone()

    if result:
        file_id, caption=result
        update.message.reply_video(video=file_id,caption=caption)
    else:
         update.message.reply_text("xato")

def check_subscription_callback(update: Update, context: CallbackContext):
    query = update.callback_query
    use_id = query.from_user.id
    query.amswer()

    if check_subscription(context.bot,use_id):
       query.message.edit_text('obuna tasdiqlandi kod kiriting')

    else:
         query.amswer("obuna boling",show_alert=True)




def add_channels(update: Update, context: CallbackContext):
    if update.message.from_user.id !=ADMIN_ID:
        return

    if not context.args:
        update.message.reply_text('addchan @kanal')
        return

    channels = context.args[0]
    cursor.execute("INSERT OR IGNOR INTO channels VALUES (?)", (channels,))
    db.commit()

    update.message.reply_text("kanal qoshildi:{channels}")

def delete_channels(update: Update, context: CallbackContext):
    if update.message.from_user.id !=ADMIN_ID:
        return

    if not context.args:
        update.message.reply_text('addchan @kanal')
        return

    channels = context.args[0]
    cursor.execute ("DELETE FROM channels WHERE channels=?",(channels))
    db.commit()

    update.message.reply_text("kanal qoshildi:{channels}")




def list_channels(update:Update,context: CallbackContext):
    if update.message.from_user.id !=ADMIN_ID:
       return

    channels=get_channels()
    if not channels:
          update.message.reply_text("kanal yo")



    text="k.royhat"
    for ch in channels:
        text +="{ch}"
    update.message.reply_text(text)


def admin_start(update:Update,context: CallbackContext):
    if update.message.from_user.id !=ADMIN_ID:
       update.message.reply_text("siz admin emassiz")
       return  CommandHandler.END

    update.message.reply_text("kino kodi")
    return MOVIE_CODE

def admin_code(update:Update,context: CallbackContext):
    context.user_data["code"] = update.message.text.strip()
    update.message.reply_text("yuklash")
    return MOVIE_FILE

def admin_file(update:Update,context: CallbackContext):
   if not update.message.video:
      update.message.reply_text("only video")
      return MOVIE_FILE

   context.user_data["file_id"] = update.message.video_id
   update.message.reply_text('matin kirit')
   return MOVIE_CAPTION


def admin_caption(update:Update,context: CallbackContext):
    cursor.execute("""
    INSERT OR REPLACE INTO movies VALUES (?,?,?)
    """,(
        context.user_data['code'],
        context.user_data['file_id'],
        update.message.text
    ))
    db.commit()

    update.message.reply_text("saqlandi")
    return  CommandHandler.END


class Filters:
    pass


def main():
    updater = Updater(TOKEN)
    db = updater.dispatcher

    admin_conv = ConversationHandler(
         entry_points=[ CommandHandler('admin',admin_start)],
         states={
            MOVIE_CODE: [MessageHandler(Filters.text & ~ Filters.command,admin_code)],
            MOVIE_FILE: [MessageHandler(Filters.text & ~ Filters.command,admin_code)],
            MOVIE_CAPTION: [MessageHandler(Filter.text,admin_caption)],

         },
         fallback=[]

    )

    db.add_handler(CommandHandler("start",start))
    db.add_handler(CommandHandler("add",add_channels))
    db.add_handler(CommandHandler("del",delete_channels))
    db.add_handler(CommandHandler("list",list_channels))

    db.add_handler(admin_conv)
    db.add_handler(CallbackQueryHandler(check_subscription_callback, pattern ="check_sup"))


    updater.start_polling()
    updater.idle()

if __name__=='__main__':
    main()