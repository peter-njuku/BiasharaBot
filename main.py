import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from .src.biasharabot.telegram_bot import telegram_app
from .src.biasharabot.whatsapp_bot import app as whatsapp_app

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await telegram_app.initialize()
    await telegram_app.Updater.start_polling()
    await telegram_app.start()
    logging.info("✅ Telegram Bot started in background (Keeping Render awake!)")

    yield

    logging.info("🛑 Shutting down Telegram Bot...")
    await telegram_app.Updater.stop()
    await telegram_app.stop()
    await telegram_app.shutdown()


master_app = FastAPI(
    title="BiasharaBot",
    description="Multi-channel fintech bot for Kenyan informal businesses",
    version="0.0.1",
    lifespan=lifespan,
)


@master_app.get("/")
async def health_check():
    return {
        "status": "health",
        "services": "BiasharaBot",
        "channels": ["telegram", "whatsapp"],
        "message": "Both bots running",
    }


app = master_app
