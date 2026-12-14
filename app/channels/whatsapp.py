"""Canal WhatsApp (WhatsApp Cloud API de Meta vía webhook)."""
from __future__ import annotations

import hashlib
import hmac
import json

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse

from app.channels.base import process_and_reply

router = APIRouter(prefix="/webhook/whatsapp", tags=["whatsapp"])


class WhatsAppMessenger:
    def __init__(self, token: str, phone_number_id: str, api_version: str = "v21.0"):
        self.url = f"https://graph.facebook.com/{api_version}/{phone_number_id}/messages"
        self.headers = {"Authorization": f"Bearer {token}"}

    async def send(self, user_id: str, text: str) -> None:
        payload = {"messaging_product": "whatsapp", "to": user_id, "type": "text", "text": {"body": text}}
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(self.url, json=payload, headers=self.headers)
            resp.raise_for_status()


def parse_payload(payload: dict) -> list[tuple[str, str, str]]:
    """Extrae (teléfono, nombre, texto) de cada mensaje de texto del payload del webhook."""
    results: list[tuple[str, str, str]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            names = {c.get("wa_id"): c.get("profile", {}).get("name", "") for c in value.get("contacts", [])}
            for msg in value.get("messages", []):
                if msg.get("type") == "text":
                    phone = msg["from"]
                    results.append((phone, names.get(phone, ""), msg["text"]["body"]))
    return results


@router.get("", response_class=PlainTextResponse)
async def verify_webhook(
    request: Request,
    mode: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
):
    """Meta llama a este endpoint una vez para verificar el webhook."""
    expected = request.app.state.settings.whatsapp_verify_token
    if mode == "subscribe" and expected and hmac.compare_digest(token, expected):
        return challenge
    raise HTTPException(status_code=403, detail="Verificación fallida")


def valid_signature(body: bytes, header: str | None, app_secret: str) -> bool:
    """Comprueba que el webhook viene de Meta (HMAC-SHA256 del cuerpo con el App Secret)."""
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header.removeprefix("sha256="), expected)


@router.post("")
async def whatsapp_webhook(request: Request, background: BackgroundTasks):
    body = await request.body()
    app_secret = request.app.state.settings.whatsapp_app_secret
    if app_secret and not valid_signature(body, request.headers.get("x-hub-signature-256"), app_secret):
        raise HTTPException(status_code=403, detail="Firma inválida")

    for phone, name, text in parse_payload(json.loads(body or b"{}")):
        background.add_task(process_and_reply, request, "whatsapp", phone, name, text)
    return {"ok": True}
