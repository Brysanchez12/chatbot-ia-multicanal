import os

os.environ.setdefault("DATABASE_URL", "sqlite://")  # la app del módulo usa memoria, no crea archivos

import pytest
from fastapi.testclient import TestClient

from app.ai import DemoProvider
from app.config import Settings
from app.main import create_app


class FakeMessenger:
    """Guarda los mensajes en una lista en lugar de enviarlos."""

    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    async def send(self, user_id: str, text: str) -> None:
        self.sent.append((user_id, text))


class FakeAI:
    name = "fake"

    def __init__(self):
        self.calls: list[list[dict]] = []

    async def reply(self, system_prompt, history):
        self.calls.append(history)
        return f"eco: {history[-1]['content']}"


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        database_url="sqlite://",
        telegram_webhook_secret="secreto-tg",
        whatsapp_verify_token="verifica-wa",
        whatsapp_app_secret="",
        admin_user="admin",
        admin_password="clave",
        history_limit=4,
    )


@pytest.fixture
def messengers():
    return {"telegram": FakeMessenger(), "whatsapp": FakeMessenger()}


@pytest.fixture
def fake_ai():
    return FakeAI()


@pytest.fixture
def client(settings, fake_ai, messengers):
    app = create_app(settings=settings, ai=fake_ai, messengers=messengers)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def demo_client(settings, messengers):
    app = create_app(settings=settings, ai=DemoProvider(), messengers=messengers)
    with TestClient(app) as c:
        yield c


ADMIN = ("admin", "clave")
