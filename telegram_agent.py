import os
import json
import tweepy
from dotenv import load_dotenv
from openai import OpenAI
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    filters,
)

load_dotenv()

# --- LOAD FILES ---
with open("system_prompt.txt", "r", encoding="utf-8") as f:
    SYSTEM_PROMPT = f.read()

with open("knowledge.txt", "r", encoding="utf-8") as f:
    KNOWLEDGE = f.read()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# --- TWITTER AUTH ---
twitter_client = tweepy.Client(
    consumer_key=os.getenv("TWITTER_CONSUMER_KEY"),
    consumer_secret=os.getenv("TWITTER_CONSUMER_SECRET"),
    access_token=os.getenv("TWITTER_ACCESS_TOKEN"),
    access_token_secret=os.getenv("TWITTER_ACCESS_TOKEN_SECRET"),
)

# --- MEMORY ---
try:
    with open("memory.json", "r", encoding="utf-8") as f:
        user_memory = json.load(f)
except:
    user_memory = {}

user_state = {}

# --- KEYBOARDS ---
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        [["Географія", "Історія"]],
        resize_keyboard=True
    )

def get_style_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🔥 Viral", callback_data="style_viral"),
            InlineKeyboardButton("🎬 Story", callback_data="style_story"),
            InlineKeyboardButton("🧠 Logic", callback_data="style_logic"),
        ]
    ])

def get_action_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("1️⃣", callback_data="1"),
            InlineKeyboardButton("2️⃣", callback_data="2"),
            InlineKeyboardButton("3️⃣", callback_data="3"),
        ],
        [InlineKeyboardButton("🔄 ще 3", callback_data="more")],
    ])

# --- FORMAT THREADS ---
def format_threads(threads):
    text = "Ось 3 треди — обери:\n\n"

    for i, thread in enumerate(threads, 1):
        if not thread:
            continue

        first = thread[0]
        second = thread[1] if len(thread) > 1 else ""

        text += f"{i}. {first[:120]}\n   {second[:120]}...\n\n"

    return text

# --- POST WITH RETRY ---
def post_thread(thread):
    prev_id = None

    for tweet in thread:
        for _ in range(3):
            try:
                if prev_id:
                    res = twitter_client.create_tweet(
                        text=tweet,
                        in_reply_to_tweet_id=prev_id
                    )
                else:
                    res = twitter_client.create_tweet(text=tweet)

                prev_id = res.data["id"]
                break
            except Exception as e:
                print("RETRY ERROR:", e)

# --- STEP 1 ---
def generate_ideas(topic, style):
    messages = [
        {"role": "system", "content": "Generate 5 surprising ideas."},
        {"role": "user", "content": topic}
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages
    )

    ideas = response.choices[0].message.content.split("\n")
    print("IDEAS:", ideas)
    return ideas

# --- STEP 2 ---
def select_best_ideas(ideas):
    ideas_text = "\n".join(ideas)

    messages = [
        {"role": "system", "content": "Pick 3 best ideas."},
        {"role": "user", "content": ideas_text}
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages
    )

    best = response.choices[0].message.content.split("\n")
    print("BEST:", best)
    return best

# --- STEP 3 ---
def generate_threads_from_ideas(ideas, topic, style):
    ideas_text = "\n".join(ideas)

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT + "\n\n" + ideas_text
        },
        {"role": "user", "content": f"{topic} {style}"}
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages
    )

    reply = response.choices[0].message.content
    print("RAW THREADS:", reply)

    try:
        data = json.loads(reply)
        threads = data.get("threads", [])

        if not threads:
            return [["Fallback thread"]] * 3

        return threads
    except:
        return [["Error generating"]] * 3

# --- STEP 4 ---
def self_check_threads(threads):
    threads_text = json.dumps(threads)

    messages = [
        {"role": "system", "content": "Score threads 1-10. Return JSON {scores:[...]}"},
        {"role": "user", "content": threads_text}
    ]

    response = client.chat.completions.create(
        model="gpt-4o-mini", messages=messages
    )

    try:
        scores = json.loads(response.choices[0].message.content)["scores"]

        ranked = sorted(zip(threads, scores), key=lambda x: x[1], reverse=True)
        return [t for t, _ in ranked]
    except:
        return threads

# --- START ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Обери тему:", reply_markup=get_main_keyboard()
    )

# --- HANDLE TEXT ---
async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.chat_id)
    text = update.message.text.lower()

    if text not in ["географія", "історія"]:
        await update.message.reply_text(
            "Обери тему 👇", reply_markup=get_main_keyboard()
        )
        return

    user_state[user_id] = {"topic": text, "style": None, "threads": []}

    await update.message.reply_text(
        "Обери стиль:", reply_markup=get_style_keyboard()
    )

# --- BUTTONS ---
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = str(query.message.chat_id)
    data = query.data

    if user_id not in user_state:
        return

    if data.startswith("style_"):
        style = data.replace("style_", "")
        topic = user_state[user_id]["topic"]

        ideas = generate_ideas(topic, style)
        best = select_best_ideas(ideas)
        threads = generate_threads_from_ideas(best, topic, style)
        threads = self_check_threads(threads)

        if not threads or len(threads) < 3:
            return

        user_state[user_id]["threads"] = threads
        user_state[user_id]["style"] = style

        await query.edit_message_text(
            format_threads(threads),
            reply_markup=get_action_keyboard()
        )
        return

    threads = user_state[user_id]["threads"]

    if data in ["1", "2", "3"]:
        thread = threads[int(data) - 1]

        post_thread(thread)

        await query.edit_message_text("✅ Опубліковано")

        await context.bot.send_message(
            chat_id=user_id,
            text="Обери наступну тему:",
            reply_markup=get_main_keyboard()
        )
        return

    elif data == "more":
        style = user_state[user_id]["style"]
        topic = user_state[user_id]["topic"]

        ideas = generate_ideas(topic, style)
        best = select_best_ideas(ideas)
        threads = generate_threads_from_ideas(best, topic, style)
        threads = self_check_threads(threads)

        user_state[user_id]["threads"] = threads

        await query.edit_message_text(
            format_threads(threads),
            reply_markup=get_action_keyboard()
        )

# --- MAIN ---
def main():
    app = ApplicationBuilder().token(os.getenv("TELEGRAM_TOKEN")).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
    app.add_handler(CallbackQueryHandler(button_handler))

    print("Bot started...")
    app.run_polling()

if __name__ == "__main__":
    main()