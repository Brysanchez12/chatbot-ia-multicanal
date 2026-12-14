"""Canal Telegram (Bot API vía webhook)."""
from __future__ import annotations

import hmac

import httpx
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request

from app.channels.base import process_and_reply

router = APIRouter(prefix="/webhook/telegram", tags=["telegram"])


class TelegramMessenger:
    def __init__(self, bot_token: str):
        self.url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    async def send(self, user_id: str, text: str) -> None:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(self.url, json={"chat_id": user_id, "text": text})
            resp.raise_for_status()


def parse_update(update: dict) -> tuple[str, str, str] | None:
    """Extrae (chat_id, nombre, texto) de un update. Devuelve None si no es un mensaje de texto."""
    message = update.get("message") or update.get("edited_message")
    if not message or "text" not in message:
        return None
    chat_id = str(message["chat"]["id"])
    sender = message.get("from", {})
    name = " ".join(filter(None, [sender.get("first_name"), sender.get("last_name")]))
    return chat_id, name, message["text"]


@router.post("")
async def telegram_webhook(
    request: Request,
    background: BackgroundTasks,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
):
    secret = request.app.state.settings.telegram_webhook_secret
    if secret and not hmac.compare_digest(x_telegram_bot_api_secret_token or "", secret):
        raise HTTPException(status_code=403, detail="Token secreto inválido")

    parsed = parse_update(await request.json())
    if parsed:
        chat_id, name, text = parsed
        background.add_task(process_and_reply, request, "telegram", chat_id, name, text)
    return {"ok": True}
