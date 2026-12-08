import logging
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.request import HTTPXRequest

from src.biasharabot.database import supabase
from src.parser.extractor import extract_transactions
from src.parser.segmenter import segment_transactions
from src.parser.tokenizer import tokenize

NAIROBI = ZoneInfo("Africa/Nairobi")
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")


logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    welcome_msg = (
        "Welcome to BiasharaBot! 🚀\n\n"
        "I'm here to help you track your business transactions.\n\n"
        "Simply send me your sales and expenses in ordinary language.\n\n"
        "Examples:\n"
        "• Sold sugar for 500\n"
        "• Bought cooking oil for 250\n"
        "• Sold maize for KES 4,500 and beans for 2,000\n"
        "• Paid transport 150\n\n"
        "I can handle multiple transactions in one message.\n\n"
        "Use /summary to see your daily business performance."
    )

    await update.effective_message.reply_text(welcome_msg)


async def summary(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    chat_id = update.effective_chat.id

    today_nairobi = datetime.now(NAIROBI).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )

    tomorrow_nairobi = today_nairobi + timedelta(days=1)

    today_utc = today_nairobi.astimezone(timezone.utc)
    tomorrow_utc = tomorrow_nairobi.astimezone(timezone.utc)

    try:
        response = (
            supabase.table("transactions")
            .select("type, amount, currency")
            .eq("chat_id", chat_id)
            .gte("created_at", today_utc.isoformat())
            .lt("created_at", tomorrow_utc.isoformat())
            .execute()
        )

        transactions = response.data

    except Exception:
        logger.exception("Failed to retrieve daily transactions")

        await update.effective_message.reply_text(
            "Sorry, I couldn't retrieve your daily summary. Please try again."
        )
        return

    if not transactions:
        await update.effective_message.reply_text(
            "You haven't recorded any transactions today yet."
        )
        return

    totals = defaultdict(
        lambda: {
            "sales": Decimal("0"),
            "expenses": Decimal("0"),
        }
    )

    for transaction in transactions:
        currency = transaction.get("currency") or "KES"
        amount = Decimal(str(transaction["amount"]))

        if transaction["type"] == "sale":
            totals[currency]["sales"] += amount

        elif transaction["type"] == "expense":
            totals[currency]["expenses"] += amount

    summary_lines = ["📊 Daily Business Summary\n"]

    for currency, values in sorted(totals.items()):
        sales = values["sales"]
        expenses = values["expenses"]
        profit = sales - expenses

        summary_lines.extend(
            [
                f"💰 Sales: {currency} {sales:,.2f}",
                f"📉 Expenses: {currency} {expenses:,.2f}",
                f"✨ Net Profit: {currency} {profit:,.2f}",
                "",
            ]
        )

    summary_lines.append("Keep growing your business! 🚀")

    await update.effective_message.reply_text("\n".join(summary_lines))


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    chat_id = update.effective_chat.id
    text = update.effective_message.text

    # 1. Tokenize the message
    tokens = tokenize(text)

    # 2. Identify transaction segments
    segments = segment_transactions(tokens)

    # 3. Extract transactions
    transactions = extract_transactions(segments)

    if not transactions:
        await update.effective_message.reply_text(
            "I couldn't identify a valid transaction in your message.\n\n"
            "Please try something like:\n"
            "• Sold sugar for 500\n"
            "• Bought cooking oil for 250\n"
            "• Paid transport 150"
        )
        return

    # Prepare all transactions for database insertion
    records = []

    for transaction in transactions:
        records.append(
            {
                "chat_id": chat_id,
                "type": transaction.transaction_type,
                "amount": str(transaction.amount),
                "currency": transaction.currency or "KES",
                "description": transaction.description,
            }
        )

    # Save transactions
    try:
        supabase.table("transactions").insert(records).execute()

    except Exception:
        logger.exception("Failed to save transactions")

        await update.effective_message.reply_text(
            "Sorry, I couldn't save your transactions. " "Please try again later."
        )
        return

    # Build confirmation message
    confirmation_lines = [
        f"✅ Successfully recorded {len(transactions)} transaction(s)!\n"
    ]

    for transaction in transactions:
        transaction_type = transaction.transaction_type.capitalize()
        currency = transaction.currency or "KES"
        description = transaction.description or "No description"

        confirmation_lines.append(
            f"• {transaction_type}: "
            f"{currency} {transaction.amount:,.2f} "
            f"— {description}"
        )

    confirmation_lines.append("\nUse /summary to view your daily performance.")

    await update.effective_message.reply_text("\n".join(confirmation_lines))


def create_telegram_app() -> Application | None:
    if not TELEGRAM_TOKEN:
        logger.error("TELEGRAM_TOKEN is not configured")
        return None

    request = HTTPXRequest(
        connect_timeout=30.0,
        read_timeout=30.0,
    )

    application = (
        Application.builder()
        .token(TELEGRAM_TOKEN)
        .request(request)
        .get_updates_request(request)
        .build()
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("summary", summary))

    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message,
        )
    )

    return application


telegram_app = create_telegram_app()
