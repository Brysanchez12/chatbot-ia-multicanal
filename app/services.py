"""Lógica del bot, independiente del canal (Telegram, WhatsApp, ...)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import AIProvider
from app.models import Conversation, Message, utcnow

WELCOME = "¡Hola! Soy un asistente con inteligencia artificial. Escríbeme tu consulta.\nUsa /reset para empezar una conversación nueva."
RESET_DONE = "Listo, empecé una conversación nueva. ¿En qué te ayudo?"


def get_or_create_conversation(db: Session, channel: str, user_id: str, user_name: str = "") -> Conversation:
    conv = db.scalar(select(Conversation).where(Conversation.channel == channel, Conversation.user_id == user_id))
    if conv is None:
        conv = Conversation(channel=channel, user_id=user_id, user_name=user_name)
        db.add(conv)
        db.flush()
    elif user_name and conv.user_name != user_name:
        conv.user_name = user_name
    return conv


def recent_history(db: Session, conversation_id: int, limit: int) -> list[dict[str, str]]:
    """Últimos `limit` mensajes en orden cronológico, en el formato que espera la IA."""
    rows = db.scalars(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id.desc()).limit(limit)
    ).all()
    return [{"role": m.role, "content": m.content} for m in reversed(rows)]


async def handle_incoming(
    db: Session,
    ai: AIProvider,
    *,
    channel: str,
    user_id: str,
    user_name: str,
    text: str,
    system_prompt: str,
    history_limit: int,
) -> str:
    """Guarda el mensaje del usuario, obtiene la respuesta y la guarda. Devuelve el texto a enviar."""
    text = text.strip()
    conv = get_or_create_conversation(db, channel, user_id, user_name)

    command = text.split()[0].lower() if text else ""
    if command == "/start":
        db.commit()
        return WELCOME
    if command == "/reset":
        for msg in list(conv.messages):
            db.delete(msg)
        db.commit()
        return RESET_DONE

    db.add(Message(conversation_id=conv.id, role="user", content=text))
    db.flush()

    history = recent_history(db, conv.id, history_limit)
    answer = await ai.reply(system_prompt, history)

    db.add(Message(conversation_id=conv.id, role="assistant", content=answer))
    conv.updated_at = utcnow()
    db.commit()
    return answer
