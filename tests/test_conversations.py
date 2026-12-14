import asyncio

import httpx

from app.ai import FALLBACK_REPLY, DemoProvider, OpenAICompatibleProvider
from tests.conftest import ADMIN

TG_HEADERS = {"X-Telegram-Bot-Api-Secret-Token": "secreto-tg"}


def send_tg(client, text, chat_id=111):
    return client.post(
        "/webhook/telegram",
        json={"message": {"chat": {"id": chat_id}, "from": {"first_name": "Ana"}, "text": text}},
        headers=TG_HEADERS,
    )


def test_el_historial_se_envia_como_contexto(client, fake_ai):
    send_tg(client, "uno")
    send_tg(client, "dos")
    ultimo = fake_ai.calls[-1]
    assert [m["content"] for m in ultimo] == ["uno", "eco: uno", "dos"]
    assert [m["role"] for m in ultimo] == ["user", "assistant", "user"]


def test_el_historial_respeta_el_limite(client, fake_ai):
    for i in range(5):
        send_tg(client, f"m{i}")
    assert len(fake_ai.calls[-1]) == 4  # history_limit=4 en los tests


def test_cada_usuario_tiene_su_propia_conversacion(client, fake_ai):
    send_tg(client, "soy el 1", chat_id=1)
    send_tg(client, "soy el 2", chat_id=2)
    assert fake_ai.calls[-1] == [{"role": "user", "content": "soy el 2"}]


def test_reset_borra_el_historial(client, fake_ai, messengers):
    send_tg(client, "recuerda esto")
    send_tg(client, "/reset")
    assert "conversación nueva" in messengers["telegram"].sent[-1][1]
    send_tg(client, "nuevo tema")
    assert fake_ai.calls[-1] == [{"role": "user", "content": "nuevo tema"}]


def test_start_envia_bienvenida_sin_llamar_a_la_ia(client, fake_ai, messengers):
    send_tg(client, "/start")
    assert fake_ai.calls == []
    assert messengers["telegram"].sent[-1][1].startswith("¡Hola!")


def test_demo_provider_responde_por_palabras_clave(demo_client):
    r = demo_client.post("/api/test-chat", json={"text": "¿Cuál es su horario?"}, auth=ADMIN)
    assert "lunes a viernes" in r.json()["reply"]


def test_proveedor_openai_compatible_envia_prompt_e_historial():
    recibido = {}

    def handler(request: httpx.Request) -> httpx.Response:
        recibido["auth"] = request.headers["authorization"]
        recibido["body"] = request.read()
        return httpx.Response(200, json={"choices": [{"message": {"content": " Respuesta IA "}}]})

    provider = OpenAICompatibleProvider("sk-test", "https://api.ejemplo.com/v1/", "modelo-x",
                                        transport=httpx.MockTransport(handler))
    reply = asyncio.run(provider.reply("sistema", [{"role": "user", "content": "hola"}]))
    assert reply == "Respuesta IA"
    assert recibido["auth"] == "Bearer sk-test"
    assert b'"model":"modelo-x"' in recibido["body"].replace(b" ", b"")


def test_proveedor_devuelve_mensaje_de_respaldo_si_la_api_falla():
    provider = OpenAICompatibleProvider("k", "https://x/v1", "m",
                                        transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    assert asyncio.run(provider.reply("s", [{"role": "user", "content": "hola"}])) == FALLBACK_REPLY


def test_demo_provider_sin_coincidencias():
    reply = asyncio.run(DemoProvider().reply("s", [{"role": "user", "content": "xyz"}]))
    assert "Modo demo" in reply
