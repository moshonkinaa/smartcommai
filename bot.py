"""
SmartCommAI LinkedIn Content Bot
================================
Telegram-бот, который автоматически генерирует статьи для LinkedIn
по вторникам и четвергам в 12:00 MSK и отправляет их в Telegram.

Использует Claude API для генерации и редактирования статей.
"""

import os
import json
import random
import logging
import asyncio
from datetime import datetime

import anthropic
from telegram import Bot, Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

# ─── Configuration ────────────────────────────────────────────────────────────

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]  # Your personal chat ID

MOSCOW_TZ = pytz.timezone("Europe/Moscow")

# ─── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ─── Topics Pool ──────────────────────────────────────────────────────────────

TOPICS_EN = [
    "5 AI Tools Every Property Manager Needs in 2026",
    "How to Reduce Tenant Turnover with Smart Communication",
    "Digital Lease Management: The End of Paper Chaos",
    "Property Maintenance Forecasting with AI",
    "European Real Estate Regulations Every Manager Should Know",
    "Why Property Managers Are Switching to AI Assistants",
    "The Hidden Costs of Manual Property Management",
    "Smart Document Management for Multi-Property Portfolios",
    "How AI Is Transforming Tenant Screening in Europe",
    "Financial Forecasting: Predict Your Property Income for Years Ahead",
    "Sustainability in Property Management: What Tenants Expect in 2026",
    "How to Handle Multi-Country Property Portfolios Efficiently",
    "The Rise of PropTech: Why Traditional Managers Are Falling Behind",
    "Automating Routine Property Inspections with AI",
    "Data-Driven Decisions in Real Estate: A Manager's Guide",
    "How European GDPR Affects Property Management Data",
    "Building a Scalable Property Management Business with Technology",
    "Predictive Maintenance: Fix Problems Before They Happen",
    "The Future of Co-Living Spaces and How to Manage Them",
    "Energy Efficiency Compliance: A Guide for EU Property Managers",
]

TOPICS_FR = [
    "5 outils IA indispensables pour tout gestionnaire immobilier en 2026",
    "Comment réduire la rotation des locataires grâce à la communication intelligente",
    "Gestion numérique des baux : la fin du chaos papier",
    "Prévision de la maintenance immobilière avec l'IA",
    "Réglementations immobilières européennes que tout gestionnaire doit connaître",
    "Pourquoi les gestionnaires immobiliers passent aux assistants IA",
    "Les coûts cachés de la gestion immobilière manuelle",
    "Gestion intelligente des documents pour les portefeuilles multi-propriétés",
    "Comment l'IA transforme la sélection des locataires en Europe",
    "Prévisions financières : anticipez vos revenus immobiliers sur plusieurs années",
    "Durabilité en gestion immobilière : les attentes des locataires en 2026",
    "Gérer efficacement un portefeuille immobilier multi-pays",
    "L'essor de la PropTech : pourquoi les gestionnaires traditionnels prennent du retard",
    "Automatiser les inspections immobilières de routine avec l'IA",
    "Décisions basées sur les données en immobilier : guide du gestionnaire",
    "Comment le RGPD européen affecte les données de gestion immobilière",
    "Construire une entreprise de gestion immobilière évolutive grâce à la technologie",
    "Maintenance prédictive : résoudre les problèmes avant qu'ils n'arrivent",
    "L'avenir du co-living et comment le gérer",
    "Conformité énergétique : guide pour les gestionnaires immobiliers de l'UE",
]

# Track used topics to avoid repetition
used_topics_file = "used_topics.json"


def load_used_topics():
    try:
        with open(used_topics_file, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"en": [], "fr": []}


def save_used_topics(used):
    with open(used_topics_file, "w") as f:
        json.dump(used, f, ensure_ascii=False, indent=2)


def pick_topic(lang: str) -> str:
    """Pick a random unused topic. Reset pool when all used."""
    topics = TOPICS_EN if lang == "en" else TOPICS_FR
    used = load_used_topics()
    used_list = used.get(lang, [])

    available = [t for t in topics if t not in used_list]
    if not available:
        used[lang] = []
        available = topics

    topic = random.choice(available)
    used.setdefault(lang, []).append(topic)
    save_used_topics(used)
    return topic


# ─── Claude API ───────────────────────────────────────────────────────────────

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

WRITER_SYSTEM = """You are an expert LinkedIn content writer for SmartCommAI — an AI-powered property management assistant for the European real estate market (smartcomm.pro).

Your role: Write engaging, professional LinkedIn articles that position SmartCommAI as a thought leader in property management technology.

Core topics: property management, AI in real estate, tenant relations, lease agreements, property maintenance, financial forecasting, European regulations, digital transformation.

Writing style:
- Professional yet approachable
- Real-world examples and scenarios
- Actionable insights
- Hook that grabs attention in first 2 lines
- Short paragraphs (2-3 sentences max)
- End with a call-to-action or thought-provoking question
- 3-5 relevant hashtags at the end
- Length: 800-1200 words

IMPORTANT: Write ONLY in the language specified. Do not mix languages.

Format:
**Title:** [title]

[body]

[hashtags]"""

EDITOR_SYSTEM = """You are a senior LinkedIn editorial specialist for SmartCommAI (smartcomm.pro).

Review and improve the article. Output ONLY the final improved version — no commentary, no scores, no explanations. Just the polished article ready to copy-paste into LinkedIn.

Improvements to make silently:
- Strengthen the opening hook
- Ensure short, scannable paragraphs
- Improve call-to-action
- Optimize hashtags
- Make tone professional but human
- Ensure mobile-friendly formatting

Maintain the same language as the original. Output the final article only."""


def generate_article(topic: str, lang: str) -> str:
    """Generate an article using the Writer agent."""
    lang_label = "English" if lang == "en" else "French"
    prompt = f'Write a LinkedIn article in {lang_label} on: "{topic}". Make it engaging for property managers and real estate professionals in Europe. Mention AI tools subtly — not salesy.'

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        system=WRITER_SYSTEM,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def edit_article(article: str) -> str:
    """Polish the article using the Editor agent."""
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4000,
        system=EDITOR_SYSTEM,
        messages=[{"role": "user", "content": f"Improve this article:\n\n{article}"}],
    )
    return response.content[0].text


# ─── Telegram Sending ─────────────────────────────────────────────────────────

bot = Bot(token=TELEGRAM_BOT_TOKEN)


async def send_article_to_telegram(article: str, lang: str, topic: str):
    """Send the finished article to Telegram with action buttons."""
    lang_flag = "🇬🇧" if lang == "en" else "🇫🇷"
    header = f"📝 *Новая статья для LinkedIn*\n{lang_flag} Тема: _{topic}_\n{'─' * 30}\n\n"

    # Telegram has a 4096 char limit per message
    full_text = header + article

    # Split into chunks if needed
    chunks = []
    while len(full_text) > 4000:
        split_at = full_text.rfind("\n", 0, 4000)
        if split_at == -1:
            split_at = 4000
        chunks.append(full_text[:split_at])
        full_text = full_text[split_at:]
    chunks.append(full_text)

    for i, chunk in enumerate(chunks):
        if i == len(chunks) - 1:
            # Last chunk — add buttons
            keyboard = InlineKeyboardMarkup([
                [
                    InlineKeyboardButton("✅ Опубликовать", callback_data="published"),
                    InlineKeyboardButton("🔄 Новая версия", callback_data=f"regenerate_{lang}"),
                ],
                [
                    InlineKeyboardButton("📋 Копировать", callback_data="copy_hint"),
                ],
            ])
            await bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=chunk,
                parse_mode="Markdown",
                reply_markup=keyboard,
            )
        else:
            await bot.send_message(
                chat_id=TELEGRAM_CHAT_ID,
                text=chunk,
                parse_mode="Markdown",
            )


# ─── Scheduled Job ────────────────────────────────────────────────────────────


async def scheduled_article_job():
    """Generate and send article. Alternates EN/FR each time."""
    now = datetime.now(MOSCOW_TZ)
    # Tuesday = EN, Thursday = FR
    lang = "en" if now.weekday() == 1 else "fr"

    topic = pick_topic(lang)
    logger.info(f"Generating {lang.upper()} article: {topic}")

    try:
        # Step 1: Writer generates
        raw_article = generate_article(topic, lang)
        logger.info("Writer done, sending to Editor...")

        # Step 2: Editor polishes
        final_article = edit_article(raw_article)
        logger.info("Editor done, sending to Telegram...")

        # Step 3: Send to Telegram
        await send_article_to_telegram(final_article, lang, topic)
        logger.info("Article sent successfully!")

    except Exception as e:
        logger.error(f"Error generating article: {e}")
        await bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text=f"⚠️ Ошибка генерации статьи: {e}\nТема: {topic}",
        )


# ─── Bot Commands ─────────────────────────────────────────────────────────────


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 *SmartCommAI LinkedIn Bot*\n\n"
        "Я генерирую статьи для LinkedIn по расписанию:\n"
        "📅 Вторник 12:00 MSK — English\n"
        "📅 Четверг 12:00 MSK — Français\n\n"
        "Команды:\n"
        "/generate\\_en — статья на английском сейчас\n"
        "/generate\\_fr — статья на французском сейчас\n"
        "/topics — показать темы\n"
        "/status — статус бота",
        parse_mode="Markdown",
    )


async def cmd_generate_en(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Генерирую статью на английском...")
    topic = pick_topic("en")
    try:
        raw = generate_article(topic, "en")
        final = edit_article(raw)
        await send_article_to_telegram(final, "en", topic)
    except Exception as e:
        await update.message.reply_text(f"⚠️ Ошибка: {e}")


async def cmd_generate_fr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ Генерирую статью на французском...")
    topic = pick_topic("fr")
    try:
        raw = generate_article(topic, "fr")
        final = edit_article(raw)
        await send_article_to_telegram(final, "fr", topic)
    except Exception as e:
        await update.message.reply_text(f"⚠️ Ошибка: {e}")


async def cmd_topics(update: Update, context: ContextTypes.DEFAULT_TYPE):
    used = load_used_topics()
    en_remaining = len([t for t in TOPICS_EN if t not in used.get("en", [])])
    fr_remaining = len([t for t in TOPICS_FR if t not in used.get("fr", [])])
    await update.message.reply_text(
        f"📚 *Пул тем*\n\n"
        f"🇬🇧 English: {en_remaining}/{len(TOPICS_EN)} осталось\n"
        f"🇫🇷 Français: {fr_remaining}/{len(TOPICS_FR)} осталось\n\n"
        f"Когда темы закончатся, пул обновится автоматически.",
        parse_mode="Markdown",
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    now = datetime.now(MOSCOW_TZ)
    await update.message.reply_text(
        f"🟢 *Бот работает*\n\n"
        f"🕐 Время MSK: {now.strftime('%H:%M %d.%m.%Y')}\n"
        f"📅 Расписание: Вт и Чт в 12:00 MSK\n"
        f"📝 Вт → English, Чт → Français",
        parse_mode="Markdown",
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "published":
        await query.edit_message_reply_markup(reply_markup=None)
        await bot.send_message(
            chat_id=TELEGRAM_CHAT_ID,
            text="✅ Отмечено как опубликовано!",
        )
    elif query.data.startswith("regenerate_"):
        lang = query.data.split("_")[1]
        await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text="🔄 Генерирую новую версию...")
        topic = pick_topic(lang)
        try:
            raw = generate_article(topic, lang)
            final = edit_article(raw)
            await send_article_to_telegram(final, lang, topic)
        except Exception as e:
            await bot.send_message(chat_id=TELEGRAM_CHAT_ID, text=f"⚠️ Ошибка: {e}")
    elif query.data == "copy_hint":
        await query.answer("Просто выделите текст статьи и скопируйте 📋", show_alert=True)


# ─── Main ─────────────────────────────────────────────────────────────────────


async def post_init(application):
    """Called after the bot app is initialized — event loop is running here."""
    scheduler = AsyncIOScheduler(timezone=MOSCOW_TZ)
    scheduler.add_job(
        scheduled_article_job,
        CronTrigger(day_of_week="tue,thu", hour=12, minute=0, timezone=MOSCOW_TZ),
        id="linkedin_article",
        name="Generate LinkedIn article",
    )
    scheduler.start()
    logger.info("Scheduler started: Tue & Thu at 12:00 MSK")


def main():
    """Start the bot with scheduler."""
    app = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # Register handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("generate_en", cmd_generate_en))
    app.add_handler(CommandHandler("generate_fr", cmd_generate_fr))
    app.add_handler(CommandHandler("topics", cmd_topics))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CallbackQueryHandler(handle_callback))

    # Run bot (event loop starts here, then post_init fires the scheduler)
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
