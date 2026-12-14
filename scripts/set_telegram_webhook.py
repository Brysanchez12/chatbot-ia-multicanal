"""Registra la URL pública del bot como webhook de Telegram.

Uso:
    python -m scripts.set_telegram_webhook https://tu-dominio.com
"""
import sys

import httpx

from app.config import get_settings


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Uso: python -m scripts.set_telegram_webhook https://tu-dominio.com")
    settings = get_settings()
    if not settings.telegram_bot_token:
        sys.exit("Falta TELEGRAM_BOT_TOKEN en el .env")

    url = sys.argv[1].rstrip("/") + "/webhook/telegram"
    resp = httpx.post(
        f"https://api.telegram.org/bot{settings.telegram_bot_token}/setWebhook",
        json={"url": url, "secret_token": settings.telegram_webhook_secret, "allowed_updates": ["message"]},
        timeout=15,
    )
    print(resp.json())


if __name__ == "__main__":
    main()
