"""Piezas comunes a todos los canales."""
from __future__ import annotations

import logging
from typing import Protocol

from fastapi import Request

from app.services import handle_incoming

logger = logging.getLogger(__name__)


class Messenger(Protocol):
    """Envía un mensaje de texto a un usuario de un canal."""

    async def send(self, user_id: str, text: str) -> None: ...


async def process_and_reply(request: Request, channel: str, user_id: str, user_name: str, text: str) -> None:
    """Se ejecuta en segundo plano: así el webhook responde 200 al instante y el canal no reintenta."""
    state = request.app.state
    settings = state.settings
    with state.session_factory() as db:
        answer = await handle_incoming(
            db,
            state.ai,
            channel=channel,
            user_id=user_id,
            user_name=user_name,
            text=text,
            system_prompt=settings.system_prompt,
            history_limit=settings.history_limit,
        )
    try:
        await state.messengers[channel].send(user_id, answer)
    except Exception:  # el error se registra; el mensaje ya quedó guardado
        logger.exception("No se pudo enviar la respuesta por %s a %s", channel, user_id)
