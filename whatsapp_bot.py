import logging
import os

import httpx
from dotenv import load_dotenv

load_dotenv()
from fastapi import FastAPI, HTTPException, Query, Request, Response

from src.biasharabot.database import supabase
from telegram_bot import DATABASE_URL, SERVICE_ROLE_KEY, parse_transaction

WA_TOKEN = os.getenv("WHATSAPP_TOKEN")
WA_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN")
WA_VERSION = os.getenv("WHATSAPP_API_VERSION", "v27.0")

logging.info(
    "WhatsApp configuration: token=%s, phone_id=%s, verify_token=%s",
    bool(WA_TOKEN),
    bool(WA_PHONE_ID),
    bool(VERIFY_TOKEN),
)


app = FastAPI()
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)


@app.get("/webhook")
async def verify_webhook(
    hub_mode: str = Query(None, alias="hub.mode"),
    hub_challenge: str = Query(None, alias="hub.challenge"),
    hub_verify_token: str = Query(None, alias="hub.verify_token"),
):
    logging.info("Webhook verification requested")
    logging.info("Mode: %s", hub_mode)
    logging.info("Received token: %s", bool(hub_verify_token))
    logging.info("Configured token: %s", bool(VERIFY_TOKEN))
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        # Return the raw challenge as plain text, not as an int or JSON
        return Response(content=hub_challenge, media_type="text/plain")
    raise HTTPException(status_code=403, detail="Verification token mismatch")


@app.post("/webhook")
async def handlewebhook(request: Request):
    data = await request.json()

    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]

        if "messages" not in value:
            return {"success": True}

        message = value["messages"][0]
        phone_number = message["from"]
        if message.get("type") != "text":
            return {"success": True}

        text = message["text"]["body"]

    except (KeyError, IndexError) as e:
        logging.warning(f"Unparseable webhook payload: {e} | data={data}")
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
    url = f"https://graph.facebook.com/{WA_VERSION}/{WA_PHONE_ID}/messages"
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

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(url, json=payload, headers=headers)
        if response.status_code >= 300:
            logging.error(
                f"WhatsApp send failed [{response.status_code}]: {response.text}"
            )
