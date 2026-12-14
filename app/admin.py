"""Panel de administración: API protegida con autenticación básica + página HTML."""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.models import Conversation, Message
from app.services import handle_incoming

security = HTTPBasic()
router = APIRouter(tags=["admin"])

ADMIN_HTML = (Path(__file__).parent / "static" / "admin.html").read_text(encoding="utf-8")


def require_admin(request: Request, credentials: HTTPBasicCredentials = Depends(security)) -> str:
    settings = request.app.state.settings
    ok_user = secrets.compare_digest(credentials.username.encode(), settings.admin_user.encode())
    ok_pass = secrets.compare_digest(credentials.password.encode(), settings.admin_password.encode())
    if not (ok_user and ok_pass):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
            headers={"WWW-Authenticate": "Basic"},
        )
    return credentials.username


def iso(dt: datetime) -> str:
    """SQLite guarda las fechas sin zona horaria: se marcan como UTC para que el navegador las convierta bien."""
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).isoformat()


class TestMessage(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    user_id: str = "panel-admin"


@router.get("/admin", response_class=HTMLResponse, dependencies=[Depends(require_admin)])
def admin_page() -> str:
    return ADMIN_HTML


@router.get("/api/stats", dependencies=[Depends(require_admin)])
def stats(request: Request) -> dict:
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    with request.app.state.session_factory() as db:
        by_channel = dict(db.execute(select(Conversation.channel, func.count()).group_by(Conversation.channel)).all())
        return {
            "conversations": sum(by_channel.values()),
            "messages": db.scalar(select(func.count()).select_from(Message)) or 0,
            "messages_24h": db.scalar(select(func.count()).select_from(Message).where(Message.created_at >= since)) or 0,
            "by_channel": by_channel,
            "ai_provider": request.app.state.ai.name,
        }


@router.get("/api/conversations", dependencies=[Depends(require_admin)])
def list_conversations(request: Request, channel: str | None = None, limit: int = 50) -> list[dict]:
    with request.app.state.session_factory() as db:
        last_msg = (
            select(Message.conversation_id, func.max(Message.id).label("last_id"))
            .group_by(Message.conversation_id)
            .subquery()
        )
        count_msg = (
            select(Message.conversation_id, func.count().label("n")).group_by(Message.conversation_id).subquery()
        )
        q = (
            select(Conversation, Message.content, count_msg.c.n)
            .outerjoin(last_msg, last_msg.c.conversation_id == Conversation.id)
            .outerjoin(Message, Message.id == last_msg.c.last_id)
            .outerjoin(count_msg, count_msg.c.conversation_id == Conversation.id)
            .order_by(Conversation.updated_at.desc())
            .limit(min(limit, 200))
        )
        if channel:
            q = q.where(Conversation.channel == channel)
        return [
            {
                "id": c.id,
                "channel": c.channel,
                "user_id": c.user_id,
                "user_name": c.user_name,
                "updated_at": iso(c.updated_at),
                "message_count": n or 0,
                "last_message": (last or "")[:120],
            }
            for c, last, n in db.execute(q).all()
        ]


@router.get("/api/conversations/{conversation_id}/messages", dependencies=[Depends(require_admin)])
def conversation_messages(request: Request, conversation_id: int) -> list[dict]:
    with request.app.state.session_factory() as db:
        if db.get(Conversation, conversation_id) is None:
            raise HTTPException(status_code=404, detail="Conversación no encontrada")
        rows = db.scalars(
            select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id)
        ).all()
        return [{"role": m.role, "content": m.content, "created_at": iso(m.created_at)} for m in rows]


@router.post("/api/test-chat", dependencies=[Depends(require_admin)])
async def test_chat(request: Request, body: TestMessage) -> dict:
    """Prueba el bot desde el panel, sin Telegram ni WhatsApp (canal "web")."""
    settings = request.app.state.settings
    with request.app.state.session_factory() as db:
        answer = await handle_incoming(
            db,
            request.app.state.ai,
            channel="web",
            user_id=body.user_id,
            user_name="Prueba desde el panel",
            text=body.text,
            system_prompt=settings.system_prompt,
            history_limit=settings.history_limit,
        )
    return {"reply": answer}
