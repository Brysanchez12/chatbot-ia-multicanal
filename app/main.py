"""Punto de entrada de la aplicación FastAPI."""
from __future__ import annotations

import logging

from fastapi import FastAPI

from app import admin
from app.ai import AIProvider, build_provider
from app.channels import telegram, whatsapp
from app.channels.base import Messenger
from app.config import Settings, get_settings
from app.database import build_session_factory

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def create_app(
    settings: Settings | None = None,
    ai: AIProvider | None = None,
    messengers: dict[str, Messenger] | None = None,
) -> FastAPI:
    """Fábrica de la app. Los parámetros permiten inyectar dobles de prueba en los tests."""
    settings = settings or get_settings()

    app = FastAPI(
        title=settings.app_name,
        description="Chatbot con IA para Telegram y WhatsApp, con historial y panel de administración.",
        version="1.0.0",
    )
    app.state.settings = settings
    app.state.session_factory = build_session_factory(settings.database_url)
    app.state.ai = ai or build_provider(
        settings.ai_api_key, settings.ai_base_url, settings.ai_model, settings.ai_timeout_seconds
    )
    app.state.messengers = messengers or {
        "telegram": telegram.TelegramMessenger(settings.telegram_bot_token),
        "whatsapp": whatsapp.WhatsAppMessenger(
            settings.whatsapp_token, settings.whatsapp_phone_number_id, settings.whatsapp_api_version
        ),
    }

    app.include_router(telegram.router)
    app.include_router(whatsapp.router)
    app.include_router(admin.router)

    @app.get("/health", tags=["sistema"])
    def health() -> dict:
        return {"status": "ok", "ai_provider": app.state.ai.name}

    return app


app = create_app()
