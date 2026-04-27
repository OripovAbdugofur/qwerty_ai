# ============================================
# 🤖 O'TKIRBEK AI - Default AI javob beradi
# Siz xohlasangiz qo'shimcha javob yozishingiz mumkin
# ============================================

import requests
import re
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# ============================================
# ⚙️ SOZLAMALAR
# ============================================

TELEGRAM_TOKEN = "8704807125:AAHhzUOYKsckhoPsFhfrL6I5-oy-awn2MT8"
GROQ_API_KEY = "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"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

ADMIN_USER_ID = 5917366146

# Savollarni saqlash
user_questions = {}


def clean_text(text):
    """Matnni xavfsiz qilish"""
    special_chars = r'[_*[]()~`>#+=|{}.!-]'
    text = re.sub(special_chars, '', str(text))
    if len(text) > 500:
        text = text[:500] + "..."
    return text


# ============================================
# 🧠 GROQ AI (Default javob beradi)
# ============================================

def groq_chat(prompt):
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system",
             "content": "Sizning ismingiz O'tkirbek AI. Sizni O'tkirbek ismli dasturchi yaratgan. Qisqa va aniq javob bering. O'zbek tilida javob bering."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 1500
    }

    try:
        response = requests.post(GROQ_URL, headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return f"API xatosi: {response.status_code}"
    except Exception as e:
        return f"Xatolik: {str(e)}"


# ============================================
# 📢 ADMIN GA XABAR (AI javobi bilan birga)
# ============================================

async def send_to_admin(bot, user_info, question, ai_answer):
    """Savol va AI javobini admin ga yuboradi"""

    question_id = f"{user_info['user_id']}_{user_info['timestamp']}"
    user_questions[question_id] = {
        "user_id": user_info['user_id'],
        "username": user_info['username'],
        "full_name": user_info['full_name'],
        "question": question,
        "ai_answer": ai_answer,
        "chat_id": user_info['chat_id']
    }

    # Tugmalar
    keyboard = [
        [
            InlineKeyboardButton("📝 Qo'shimcha javob yozish", callback_data=f"add_{question_id}"),
            InlineKeyboardButton("✅ Javobni ko'rish", callback_data=f"view_{question_id}")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    safe_name = clean_text(user_info['full_name'][:30])
    safe_question = clean_text(question[:200])
    safe_answer = clean_text(ai_answer[:300])

    message_text = (
        f"📨 YANGI SAVOL!\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 Foydalanuvchi: {safe_name}\n"
        f"🆔 Username: @{user_info['username']}\n"
        f"\n💬 SAVOL:\n{safe_question}\n"
        f"\n🤖 O'tkirbek AI JAVOBI:\n{safe_answer}"
    )

    await bot.send_message(
        chat_id=ADMIN_USER_ID,
        text=message_text,
        reply_markup=reply_markup
    )


# ============================================
# 📨 ADMIN TUGMALARI
# ============================================

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    action, question_id = data.split("_", 1)

    question_data = user_questions.get(question_id)
    if not question_data:
        await query.edit_message_text("❌ Savol topilmadi.")
        return

    if action == "view":
        # Javobni ko'rish
        await query.edit_message_text(
            f"📋 SAVOL VA JAVOB\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 Foydalanuvchi: {question_data['full_name']}\n"
            f"💬 Savol:\n{question_data['question'][:300]}\n"
            f"\n🤖 O'tkirbek AI javobi:\n{question_data['ai_answer'][:500]}"
        )

    elif action == "add":
        # Qo'shimcha javob yozish
        context.user_data["reply_to"] = question_id
        await query.edit_message_text(
            f"✍️ QO'SHIMCHA JAVOB YOZING\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 Foydalanuvchi: {question_data['full_name']}\n"
            f"💬 Savol:\n{question_data['question'][:200]}\n"
            f"\n🤖 O'tkirbek AI javobi allaqachon yuborilgan.\n"
            f"Siz qo'shimcha javob yozishingiz mumkin.\n\n"
            f"📝 Javobingizni yozing:"
        )


async def handle_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin qo'shimcha javob yozganda"""
    if update.effective_user.id != ADMIN_USER_ID:
        return

    reply_id = context.user_data.get("reply_to")
    if not reply_id:
        return

    question_data = user_questions.get(reply_id)
    if not question_data:
        await update.message.reply_text("❌ Savol topilmadi.")
        context.user_data.pop("reply_to", None)
        return

    admin_answer = update.message.text
    user_chat_id = question_data["chat_id"]
    safe_admin_answer = clean_text(admin_answer)

    # Foydalanuvchiga qo'shimcha javob yuborish
    await context.bot.send_message(
        chat_id=user_chat_id,
        text=f"👨‍💻 QO'SHIMCHA JAVOB:\n\n{safe_admin_answer}"
    )

    await update.message.reply_text(
        f"✅ Qo'shimcha javob yuborildi!\n"
        f"👤 Foydalanuvchi: {question_data['full_name']}"
    )

    context.user_data.pop("reply_to", None)


# ============================================
# 📱 FOYDALANUVCHI XABARI (AI avtomat javob beradi)
# ============================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 O'tkirbek AI\n\n"
        "Savolingizni yozing, men javob beraman.\n"
        "/help - Yordam"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📖 Yordam:\n\n"
        "• Istalgan savolingizni yozishingiz mumkin\n"
        "• Men sizga tez va aniq javob beraman\n"
        "• /start - botni qayta ishga tushiradi\n\n"
        "👨‍💻 Meni O'tkirbek ismli dasturchi yaratgan."
    )


async def handle_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_message = update.message.text
    user = update.effective_user
    chat = update.effective_chat

    await update.message.reply_chat_action("typing")

    # 1. AI JAVOB BERADI (DEFAULT)
    ai_answer = groq_chat(user_message)
    safe_ai_answer = clean_text(ai_answer)

    # Foydalanuvchiga AI javobini yuborish
    await update.message.reply_text(f"🤖 {safe_ai_answer}")

    # 2. SAVOL VA AI JAVOBINI ADMIN GA YUBORISH
    user_info = {
        "full_name": user.full_name or "No name",
        "username": user.username or "no_username",
        "user_id": user.id,
        "chat_id": chat.id,
        "timestamp": str(update.message.message_id)
    }

    await send_to_admin(update.get_bot(), user_info, user_message, ai_answer)


# ============================================
# 🚀 ISHGA TUSHIRISH
# ============================================

def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & filters.User(ADMIN_USER_ID), handle_admin_reply))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND & ~filters.User(ADMIN_USER_ID), handle_user))

    print("🤖 O'tkirbek AI ishga tushdi...")
    print("📢 Default AI javob beradi, siz qo'shimcha yozishingiz mumkin!")
    app.run_polling()


if __name__ == "__main__":
    main()
