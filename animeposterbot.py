import html
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

# ================== SETTINGS ==================
BOT_TOKEN = "BOT_TOKEN"      # @BotFather থেকে নেওয়া টোকেন
ADMIN_IDS = [9094410771]                # শুধু তুমি (বা তোমার অ্যাডমিনরা) বট ইউজ করতে পারবে
DEFAULT_CHANNEL = None                 # যেমন: -1001234567890 বা "@mychannel" (পরে /setchannel দিয়েও বদলানো যাবে)
# ==============================================


def watch_btn(url):
    """Blue (primary style) Watch Now button."""
    return InlineKeyboardButton("▶️ Watch Now", url=url, api_kwargs={"style": "primary"})

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

POSTER, NAME, SEASON, EPISODE, AUDIO, GENRES, LINK = range(7)


def is_admin(update: Update) -> bool:
    return update.effective_user is not None and update.effective_user.id in ADMIN_IDS


def get_channel(context: ContextTypes.DEFAULT_TYPE):
    return context.bot_data.get("channel", DEFAULT_CHANNEL)


# ---------- Conversation ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("⛔ You are not allowed to use this bot.")
        return ConversationHandler.END
    context.user_data.clear()
    await update.message.reply_text(
        "🎌 <b>Anime Post Maker</b>\n\n📸 প্রথমে এনিমের <b>পোস্টার</b> পাঠাও।\n\n(বাতিল করতে /cancel)",
        parse_mode=ParseMode.HTML,
    )
    return POSTER


async def get_poster(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["poster"] = update.message.photo[-1].file_id
    await update.message.reply_text("✍️ এনিমের <b>নাম</b> লেখো:", parse_mode=ParseMode.HTML)
    return NAME


async def poster_invalid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ দয়া করে একটা ছবি (photo) পাঠাও।")
    return POSTER


async def get_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["name"] = update.message.text.strip()
    await update.message.reply_text("📺 <b>সিজন</b> লেখো (যেমন: 1):", parse_mode=ParseMode.HTML)
    return SEASON


async def get_season(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["season"] = update.message.text.strip()
    await update.message.reply_text("🎞 <b>এপিসোড</b> লেখো (যেমন: 1-12 বা 05):", parse_mode=ParseMode.HTML)
    return EPISODE


async def get_episode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["episode"] = update.message.text.strip()
    await update.message.reply_text("🔊 <b>অডিও</b> লেখো (যেমন: Hindi Dub / Hindi + English):", parse_mode=ParseMode.HTML)
    return AUDIO


async def get_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["audio"] = update.message.text.strip()
    await update.message.reply_text("🎭 <b>Genres</b> লেখো (যেমন: Action, Fantasy, Adventure):", parse_mode=ParseMode.HTML)
    return GENRES


async def get_genres(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["genres"] = update.message.text.strip()
    await update.message.reply_text("🔗 <b>চ্যানেল লিঙ্ক</b> দাও (যেমন: https://t.me/yourchannel):", parse_mode=ParseMode.HTML)
    return LINK


def build_caption(d: dict) -> str:
    e = html.escape
    return (
        f"🎬 <b>{e(d['name'])}</b>\n\n"
        f"📺 <b>Season:</b> {e(d['season'])}\n"
        f"🎞 <b>Episode:</b> {e(d['episode'])}\n"
        f"🔊 <b>Audio:</b> {e(d['audio'])}\n"
        f"🎭 <b>Genres:</b> {e(d['genres'])}\n\n"
        f"👇 Click the button below to watch"
    )


async def get_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text.strip()
    if not link.startswith(("http://", "https://", "tg://")):
        if link.startswith("t.me/"):
            link = "https://" + link
        elif link.startswith("@"):
            link = "https://t.me/" + link[1:]
        else:
            await update.message.reply_text("❌ সঠিক লিঙ্ক দাও (https://t.me/... )")
            return LINK

    d = dict(context.user_data)
    d["link"] = link

    # প্রিভিউ: Watch Now + Forward বাটন
    keyboard = InlineKeyboardMarkup([
        [watch_btn(link)],
        [InlineKeyboardButton("📤 Forward to Channel", callback_data="fwd")],
    ])
    sent = await update.message.reply_photo(
        photo=d["poster"],
        caption=build_caption(d),
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard,
    )

    # এই প্রিভিউ মেসেজের ডাটা সেভ রাখা হলো, যাতে বাটন চাপলে চ্যানেলে পাঠানো যায়
    posts = context.bot_data.setdefault("posts", {})
    posts[(sent.chat_id, sent.message_id)] = d

    if not get_channel(context):
        await update.message.reply_text(
            "⚠️ এখনো চ্যানেল সেট করা নেই। আগে এটা দাও:\n<code>/setchannel @yourchannel</code>\nবা\n<code>/setchannel -1001234567890</code>",
            parse_mode=ParseMode.HTML,
        )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ বাতিল করা হয়েছে। আবার শুরু করতে /start দাও।")
    return ConversationHandler.END


# ---------- Forward button ----------
async def forward_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query.from_user.id not in ADMIN_IDS:
        await query.answer("⛔ Not allowed", show_alert=True)
        return

    channel = get_channel(context)
    if not channel:
        await query.answer("আগে /setchannel দিয়ে চ্যানেল সেট করো", show_alert=True)
        return

    key = (query.message.chat_id, query.message.message_id)
    d = context.bot_data.get("posts", {}).get(key)
    if not d:
        await query.answer("পোস্টের ডাটা পাওয়া যায়নি, নতুন করে /start দাও", show_alert=True)
        return

    try:
        # চ্যানেলে শুধু Watch Now বাটন যাবে
        await context.bot.send_photo(
            chat_id=channel,
            photo=d["poster"],
            caption=build_caption(d),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([[watch_btn(d["link"])]]),
        )
    except Exception as ex:
        await query.answer("❌ পোস্ট হয়নি! বট চ্যানেলের অ্যাডমিন কিনা চেক করো", show_alert=True)
        logging.error("Forward failed: %s", ex)
        return

    # প্রিভিউতে Forward বাটন সরিয়ে "Forwarded" দেখানো
    await query.edit_message_reply_markup(InlineKeyboardMarkup([
        [watch_btn(d["link"])],
        [InlineKeyboardButton("✅ Forwarded", callback_data="done")],
    ]))
    await query.answer("🚀 চ্যানেলে পাঠানো হয়েছে!")


async def done_cb(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.callback_query.answer("ইতিমধ্যে পাঠানো হয়েছে ✅")


# ---------- Set channel ----------
async def set_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    if not context.args:
        await update.message.reply_text(
            "ব্যবহার: <code>/setchannel @yourchannel</code> বা <code>/setchannel -1001234567890</code>",
            parse_mode=ParseMode.HTML,
        )
        return
    ch = context.args[0]
    if ch.lstrip("-").isdigit():
        ch = int(ch)
    context.bot_data["channel"] = ch
    await update.message.reply_text(f"✅ চ্যানেল সেট হয়েছে: {ch}")


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    text = filters.TEXT & ~filters.COMMAND

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start), CommandHandler("post", start)],
        states={
            POSTER: [MessageHandler(filters.PHOTO, get_poster), MessageHandler(text, poster_invalid)],
            NAME: [MessageHandler(text, get_name)],
            SEASON: [MessageHandler(text, get_season)],
            EPISODE: [MessageHandler(text, get_episode)],
            AUDIO: [MessageHandler(text, get_audio)],
            GENRES: [MessageHandler(text, get_genres)],
            LINK: [MessageHandler(text, get_link)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    app.add_handler(conv)
    app.add_handler(CommandHandler("setchannel", set_channel))
    app.add_handler(CallbackQueryHandler(forward_cb, pattern="^fwd$"))
    app.add_handler(CallbackQueryHandler(done_cb, pattern="^done$"))
    app.run_polling()


if __name__ == "__main__":
    main()
