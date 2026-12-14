from tests.conftest import ADMIN

TG_HEADERS = {"X-Telegram-Bot-Api-Secret-Token": "secreto-tg"}


def test_panel_requiere_autenticacion(client):
    assert client.get("/admin").status_code == 401
    assert client.get("/api/stats", auth=("admin", "mala")).status_code == 401


def test_panel_carga_con_credenciales(client):
    r = client.get("/admin", auth=ADMIN)
    assert r.status_code == 200 and "Chatbot IA Multicanal" in r.text


def test_estadisticas_y_listado(client):
    client.post("/webhook/telegram", json={"message": {"chat": {"id": 7}, "from": {"first_name": "Ana"}, "text": "hola"}},
                headers=TG_HEADERS)
    client.post("/webhook/whatsapp", json={"entry": [{"changes": [{"value": {
        "contacts": [{"wa_id": "593", "profile": {"name": "Luis"}}],
        "messages": [{"from": "593", "type": "text", "text": {"body": "buenas"}}]}}]}]})

    stats = client.get("/api/stats", auth=ADMIN).json()
    assert stats["conversations"] == 2
    assert stats["messages"] == 4
    assert stats["by_channel"] == {"telegram": 1, "whatsapp": 1}

    convs = client.get("/api/conversations", auth=ADMIN).json()
    assert {c["user_name"] for c in convs} == {"Ana", "Luis"}
    assert all(c["message_count"] == 2 for c in convs)

    solo_wa = client.get("/api/conversations?channel=whatsapp", auth=ADMIN).json()
    assert [c["user_name"] for c in solo_wa] == ["Luis"]
    assert solo_wa[0]["last_message"] == "eco: buenas"


def test_mensajes_de_una_conversacion(client):
    client.post("/api/test-chat", json={"text": "probando"}, auth=ADMIN)
    conv = client.get("/api/conversations?channel=web", auth=ADMIN).json()[0]
    msgs = client.get(f"/api/conversations/{conv['id']}/messages", auth=ADMIN).json()
    assert [m["content"] for m in msgs] == ["probando", "eco: probando"]


def test_conversacion_inexistente(client):
    assert client.get("/api/conversations/999/messages", auth=ADMIN).status_code == 404


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "ai_provider": "fake"}
