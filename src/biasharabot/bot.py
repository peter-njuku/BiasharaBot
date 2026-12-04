import logging
import os
import re
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from supabase import Client, create_client
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.request import HTTPXRequest

NAIROBI = ZoneInfo("Africa/Nairobi")

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
DATABASE_URL = os.getenv("DATABASE_URL")
SERVICE_ROLE_KEY = os.getenv("SERVICE_ROLE_KEY")

supabase: Client = create_client(DATABASE_URL, SERVICE_ROLE_KEY)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


def parse_transaction(text: str) -> tuple[str | None, int | None]:
    text = text.lower().strip()

    sale_pattern = r"(?:nimeuza|imetoka|sale|mauzo|kupata|umepata).*?(\d+)"
    sales_match = re.search(sale_pattern, text)

    expense_pattern = (
        r"(?:nimenunua|nimebuy|nimebai|imetoka|expense|gharama|fare|kula|lipa).*?(\d+)"
    )
    expense_match = re.search(expense_pattern, text)

    if sales_match:
        return "sale", int(sales_match.group(1))
    elif expense_match:
        return "expense", int(expense_match.group(1))
    return None, None


async def start(update: Update, contex: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    welcome_msg = (
        "Sawa! BiasharaBot is ready. 🚀\n\n"
        "Just text me your daily business like you're talking to a friend:\n"
        "• 'Nimeuza laptop 25000'\n"
        "• 'Nimenunua water pipes 2000 na fare 100'\n\n"
        "Type /summary to see your profit for today."
    )
    await update.message.reply_text(welcome_msg)


async def summary(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id

    today_nairobi = datetime.now(NAIROBI).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    today_utc = today_nairobi.astimezone(timezone.utc)
    response = (
        supabase.table("transactions")
        .select("*")
        .eq("chat_id", chat_id)
        .gte("created_at", today_utc.isoformat())
        .execute()
    )
    transactions = response.data

    total_sales = sum(t["amount"] for t in transactions if t["type"] == "sale")
    total_expenses = sum(t["amount"] for t in transactions if t["type"] == "expense")
    profit = total_sales - total_expenses
    summary_msg = (
        f"📊 *Daily Summary*\n\n"
        f"💰 Total Sales: KES {total_sales:,.0f}\n"
        f"📉 Total Expenses: KES {total_expenses:,.0f}\n"
        f"✨ *Net Profit: KES {profit:,.0f}*\n\n"
        f"Keep it up! Faida ni halali."
    )
    await update.message.reply_text(summary_msg, parse_mode="Markdown")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    text = update.message.text

    tx_type, amount = parse_transaction(text)
    if tx_type is not None and amount is not None and amount > 0:
        supabase.table("transactions").insert(
            {
                "chat_id": chat_id,
                "type": tx_type,
                "amount": amount,
                "description": text,
            }
        ).execute()

        if tx_type == "sale":
            await update.message.reply_text(
                f"✅ Recorded! Sale of KES {amount:,.0f}. Mauzo yameingia!"
            )
        else:
            await update.message.reply_text(
                f"✅ Recorded! Expense of KES {amount:,.0f}. Gharama imekwenda."
            )
    else:
        await update.message.reply_text(
            "Samahani, sikuweza kuelewa. Tafadhali andika kitu kama 'Nimeuza 500' au 'Nimenunua 200'."
        )


def main() -> None:
    if not TELEGRAM_TOKEN:
        print("No telegram token")
        return
    request = HTTPXRequest(connect_timeout=30.0, read_timeout=30.0)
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
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    print("Bot is polling...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
