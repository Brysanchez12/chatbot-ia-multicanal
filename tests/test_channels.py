import hashlib
import hmac
import json

from app.channels.telegram import parse_update
from app.channels.whatsapp import parse_payload, valid_signature


def tg_update(text: str, chat_id: int = 111, name: str = "Ana") -> dict:
    return {"update_id": 1, "message": {"chat": {"id": chat_id}, "from": {"first_name": name}, "text": text}}


def wa_payload(text: str, phone: str = "593900000000", name: str = "Luis") -> dict:
    return {
        "entry": [{"changes": [{"value": {
            "contacts": [{"wa_id": phone, "profile": {"name": name}}],
            "messages": [{"from": phone, "type": "text", "text": {"body": text}}],
        }}]}]
    }


# ---------- Telegram ----------

def test_telegram_rechaza_token_secreto_incorrecto(client):
    r = client.post("/webhook/telegram", json=tg_update("hola"), headers={"X-Telegram-Bot-Api-Secret-Token": "malo"})
    assert r.status_code == 403


def test_telegram_responde_y_envia_mensaje(client, messengers):
    r = client.post("/webhook/telegram", json=tg_update("hola"), headers={"X-Telegram-Bot-Api-Secret-Token": "secreto-tg"})
    assert r.status_code == 200
    assert messengers["telegram"].sent == [("111", "eco: hola")]


def test_telegram_ignora_mensajes_sin_texto(client, messengers):
    update = {"update_id": 2, "message": {"chat": {"id": 1}, "sticker": {}}}
    r = client.post("/webhook/telegram", json=update, headers={"X-Telegram-Bot-Api-Secret-Token": "secreto-tg"})
    assert r.status_code == 200
    assert messengers["telegram"].sent == []


def test_parse_update_extrae_nombre_completo():
    upd = {"message": {"chat": {"id": 5}, "from": {"first_name": "Ana", "last_name": "Pérez"}, "text": "hi"}}
    assert parse_update(upd) == ("5", "Ana Pérez", "hi")


# ---------- WhatsApp ----------

def test_whatsapp_verificacion_correcta(client):
    params = {"hub.mode": "subscribe", "hub.verify_token": "verifica-wa", "hub.challenge": "12345"}
    r = client.get("/webhook/whatsapp", params=params)
    assert r.status_code == 200 and r.text == "12345"


def test_whatsapp_verificacion_con_token_incorrecto(client):
    params = {"hub.mode": "subscribe", "hub.verify_token": "otro", "hub.challenge": "12345"}
    assert client.get("/webhook/whatsapp", params=params).status_code == 403


def test_whatsapp_responde_y_envia_mensaje(client, messengers):
    r = client.post("/webhook/whatsapp", json=wa_payload("¿tienen envíos?"))
    assert r.status_code == 200
    assert messengers["whatsapp"].sent == [("593900000000", "eco: ¿tienen envíos?")]


def test_parse_payload_ignora_mensajes_que_no_son_texto():
    payload = wa_payload("hola")
    payload["entry"][0]["changes"][0]["value"]["messages"].append({"from": "1", "type": "image"})
    assert parse_payload(payload) == [("593900000000", "Luis", "hola")]


def test_firma_de_meta():
    body = json.dumps(wa_payload("hola")).encode()
    firma = "sha256=" + hmac.new(b"app-secret", body, hashlib.sha256).hexdigest()
    assert valid_signature(body, firma, "app-secret")
    assert not valid_signature(body, firma, "otro-secret")
    assert not valid_signature(body, None, "app-secret")


def test_whatsapp_rechaza_firma_invalida(client):
    client.app.state.settings.whatsapp_app_secret = "app-secret"
    r = client.post("/webhook/whatsapp", content=json.dumps(wa_payload("hola")),
                    headers={"Content-Type": "application/json", "X-Hub-Signature-256": "sha256=falsa"})
    assert r.status_code == 403
