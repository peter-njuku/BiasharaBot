import logging
import os

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from supabase import Client, create_client

from .telegram_bot import DATABASE_URL, SERVICE_ROLE_KEY, parse_transaction

load_dotenv()
WA_TOKEN = os.getenv("WHATSAPP_TOKEN")
WA_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")

supabase: Client = create_client(DATABASE_URL, SERVICE_ROLE_KEY)
app = FastAPI()
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)


@app.get("/webhook")
async def verify_webhook(hub_mode: str, hub_challenge: str, hub_verify_token: str):
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@app.post("/webhook")
async def handlewebhook(request: Request):
    data = await request.json()

    try:
        entry = data["entry"][0]
        changes = data["changes"][0]
        value = changes["value"]

        if "messages" not in value:
            return {"success": True}

        message = value["message"][0]
        phone_number = message["from"]
        text = message["text"]["body"]

    except (KeyError, IndexError):
        return {"success": True}

    tx_type, amount = parse_transaction(text)
    if tx_type is not None and amount is not None and amount > 0:
        supabase.table("transactions").insert(
            {
                "chat_id": int(phone_number),
                "type": tx_type,
                "amount": amount,
                "description": text,
            }
        ).execute()
        reply_text = f"✅ Recorded! {'Sale' if tx_type == 'sale' else 'Expense'} of KES {amount:,.0f}."
    else:
        reply_text = "Samahani, sikuweza kuelewa. Tafadhali andika kitu kama 'Nimeuza 500' au 'Nimenunua 200'."

    # --- SEND REPLY BACK TO WHATSAPP ---
    await send_whatsapp_message(phone_number, reply_text)
    return {"success": True}


async def send_whatsapp_message(to_number: str, message: str):
    """Sends a text message back to the user via Meta's Graph API."""
    url = f"https://graph.facebook.com/v18.0/{WA_PHONE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WA_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message},
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers)
        if response.status_code != 200:
            logging.error(f"Failed to send WhatsApp message: {response.text}")
