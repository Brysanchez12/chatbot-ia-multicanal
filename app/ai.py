"""Proveedores de IA.

- OpenAICompatibleProvider: llama a cualquier API con el formato /chat/completions de OpenAI
  (OpenAI, Groq, OpenRouter, Ollama, LM Studio...). Solo cambia AI_BASE_URL y AI_MODEL.
- DemoProvider: respuestas por reglas, sin API key. Sirve para probar el bot y para los tests.
"""
from __future__ import annotations

import logging
from typing import Protocol

import httpx

logger = logging.getLogger(__name__)

FALLBACK_REPLY = "Lo siento, tuve un problema para responder. ¿Puedes intentarlo de nuevo en un momento?"


class AIProvider(Protocol):
    name: str

    async def reply(self, system_prompt: str, history: list[dict[str, str]]) -> str: ...


class OpenAICompatibleProvider:
    name = "openai-compatible"

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 30.0,
        transport: httpx.AsyncBaseTransport | None = None,  # permite simular la API en tests
    ):
        self.transport = transport
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def reply(self, system_prompt: str, history: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, *history],
            "temperature": 0.4,
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout, transport=self.transport) as client:
                resp = await client.post(f"{self.base_url}/chat/completions", json=payload, headers=headers)
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"].strip()
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            logger.error("Error llamando al proveedor de IA: %s", exc)
            return FALLBACK_REPLY


class DemoProvider:
    """Respuestas simples por palabras clave. No necesita conexión ni API key."""

    name = "demo"

    RULES: list[tuple[tuple[str, ...], str]] = [
        (("hola", "buenas", "buenos"), "¡Hola! Soy el asistente virtual. ¿En qué te puedo ayudar?"),
        (("horario", "hora", "abren", "atienden"), "Atendemos de lunes a viernes de 08:00 a 18:00 y sábados de 09:00 a 13:00."),
        (("precio", "costo", "cuánto", "cuanto"), "Con gusto. ¿Sobre qué producto o servicio quieres saber el precio?"),
        (("gracias",), "¡Con gusto! Si necesitas algo más, aquí estoy."),
        (("humano", "persona", "asesor"), "Te comunico con un asesor. Te escribirá en breve por este mismo chat."),
    ]

    async def reply(self, system_prompt: str, history: list[dict[str, str]]) -> str:
        last = history[-1]["content"].lower() if history else ""
        for keywords, answer in self.RULES:
            if any(k in last for k in keywords):
                return answer
        return "Modo demo: recibí tu mensaje. Configura AI_API_KEY para obtener respuestas con IA."


def build_provider(api_key: str, base_url: str, model: str, timeout: float) -> AIProvider:
    if api_key:
        return OpenAICompatibleProvider(api_key, base_url, model, timeout)
    logger.warning("AI_API_KEY no configurada: usando DemoProvider (respuestas por reglas).")
    return DemoProvider()
