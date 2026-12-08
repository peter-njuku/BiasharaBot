"""
Main Orchestrator for BiasharaBot.
Runs both Telegram and WhatsApp bots on a single Render instance.
"""

import logging
from contextlib import asynccontextmanager

# Direct imports from the root directory
from dotenv import load_dotenv
from fastapi import FastAPI

from telegram_bot import telegram_app
from whatsapp_bot import app as whatsapp_app

# --- Load Environment Variables ---
load_dotenv()

# --- Logging ---
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)


# --- Lifespan: Start Telegram bot when FastAPI boots ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.info("FASTAPI STARTUP BEGIN")

    yield

    logging.info("FASTAPI SHUTDOWN")


# async def lifespan(app: FastAPI):
#     """Starts the Telegram bot in the background when FastAPI starts."""
#     # STARTUP
#     await telegram_app.initialize()
#     await telegram_app.updater.start_polling()
#     await telegram_app.start()
#     logging.info("✅ Telegram Bot started in background (Keeping Render awake!)")
#
#     yield
#
#     # SHUTDOWN
#     logging.info("🛑 Shutting down Telegram Bot...")
#     await telegram_app.updater.stop()
#     await telegram_app.stop()
#     await telegram_app.shutdown()


# --- Create Master FastAPI App ---
master_app = FastAPI(
    title="BiasharaBot",
    description="Multi-channel fintech bot for Kenyan informal businesses",
    version="1.0.0",
    lifespan=lifespan,
)

# --- Mount WhatsApp routes onto master app ---
master_app.routes.extend(whatsapp_app.routes)


# --- Health Check Endpoint ---
@master_app.get("/")
async def health_check():
    return {
        "status": "healthy",
        "service": "BiasharaBot",
        "channels": ["telegram", "whatsapp"],
        "message": "Both bots are running! 🚀",
    }


# --- Expose for uvicorn ---
app = master_app
