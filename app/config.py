"""Configuración de la aplicación, leída desde variables de entorno o un archivo .env."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Chatbot IA Multicanal"
    database_url: str = "sqlite:///./data/chatbot.db"

    # Proveedor de IA (cualquier API compatible con OpenAI: OpenAI, Groq, OpenRouter, Ollama...)
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 30.0
    system_prompt: str = (
        "Eres el asistente virtual de un negocio. Respondes en español, de forma breve, "
        "amable y clara. Si no sabes algo, lo dices y ofreces contactar a una persona."
    )
    history_limit: int = 10  # mensajes previos que se envían como contexto

    # Telegram
    telegram_bot_token: str = ""
    telegram_webhook_secret: str = ""

    # WhatsApp Cloud API (Meta)
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = ""
    whatsapp_app_secret: str = ""  # si se define, se valida la firma X-Hub-Signature-256
    whatsapp_api_version: str = "v21.0"

    # Panel de administración
    admin_user: str = "admin"
    admin_password: str = "cambia-esta-clave"


@lru_cache
def get_settings() -> Settings:
    return Settings()
