# 🤖 Chatbot IA Multicanal (Telegram + WhatsApp)

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00)
![Docker](https://img.shields.io/badge/Docker-listo-2496ED?logo=docker&logoColor=white)
![Tests](https://img.shields.io/badge/tests-25%20pasando-brightgreen)

Asistente virtual con inteligencia artificial que atiende a los clientes de un negocio por **Telegram y WhatsApp** con **un solo backend**. Guarda el historial de cada conversación para responder con contexto e incluye un **panel web** para revisar las conversaciones y probar el bot.

![Panel de administración](docs/panel.png)

## ✨ Funcionalidades

- **Multicanal:** Telegram (Bot API) y WhatsApp (Cloud API de Meta) comparten la misma lógica. Agregar un canal nuevo es escribir un *parser* y un *messenger*.
- **IA con memoria:** envía los últimos *N* mensajes como contexto para que el bot recuerde la conversación.
- **Proveedor de IA intercambiable:** funciona con cualquier API compatible con OpenAI (OpenAI, Groq, OpenRouter, Ollama…) cambiando solo dos variables de entorno.
- **Modo demo sin API key:** responde por reglas, así se puede probar todo sin pagar nada.
- **Panel de administración** con autenticación: estadísticas, conversaciones por canal, historial completo y un chat de prueba.
- **Seguridad en los webhooks:** valida el *secret token* de Telegram y la firma HMAC-SHA256 (`X-Hub-Signature-256`) de Meta.
- **Respuesta inmediata:** los webhooks responden `200` al instante y procesan el mensaje en segundo plano, para que Telegram o Meta no reintenten el envío.
- Comandos `/start` y `/reset` (borrar el historial).
- **25 tests automatizados**, Docker y GitHub Actions.

## 🏗️ Arquitectura

```mermaid
flowchart LR
    TG[Usuario Telegram] -->|webhook| API
    WA[Usuario WhatsApp] -->|webhook| API
    subgraph API[FastAPI]
        P[Parser del canal] --> S[Servicio de conversación]
        S --> DB[(SQLite / SQLAlchemy)]
        S --> IA[Proveedor de IA]
        S --> M[Messenger del canal]
    end
    IA -->|/chat/completions| LLM[OpenAI · Groq · Ollama]
    M -->|sendMessage / messages| TG
    M --> WA
    ADMIN[Panel admin] -->|API REST + Basic Auth| API
```

```
app/
├── main.py            # Fábrica de la app (inyección de dependencias para tests)
├── config.py          # Configuración con pydantic-settings (.env)
├── database.py        # Engine y sesiones de SQLAlchemy
├── models.py          # Conversation, Message
├── services.py        # Lógica del bot, independiente del canal
├── ai.py              # Proveedor compatible con OpenAI + proveedor demo
├── admin.py           # API y página del panel
├── channels/
│   ├── base.py        # Procesamiento en segundo plano y protocolo Messenger
│   ├── telegram.py    # Webhook + envío por Bot API
│   └── whatsapp.py    # Verificación, firma, webhook + envío por Cloud API
└── static/admin.html  # Panel (HTML + JS sin dependencias)
scripts/               # Registrar webhook de Telegram, cargar datos de ejemplo
tests/                 # pytest
```

## 🚀 Cómo ejecutarlo

### Opción 1: local

```bash
git clone https://github.com/Brysanchez12/chatbot-ia-multicanal.git
cd chatbot-ia-multicanal
python -m venv .venv && source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                  # completa tus valores
python -m scripts.seed_demo                           # (opcional) conversaciones de ejemplo
uvicorn app.main:app --reload
```

- Panel: http://localhost:8000/admin (usuario y clave de `ADMIN_USER` / `ADMIN_PASSWORD`)
- Documentación interactiva de la API: http://localhost:8000/docs

### Opción 2: Docker

```bash
cp .env.example .env
docker compose up --build
```

## 🔌 Conectar los canales

Los webhooks necesitan una URL pública con HTTPS. Para desarrollo, puedes usar [ngrok](https://ngrok.com/) (`ngrok http 8000`). Para producción, Render, Railway o un VPS.

**Telegram**
1. Crea el bot con [@BotFather](https://t.me/BotFather) y copia el token en `TELEGRAM_BOT_TOKEN`.
2. Registra el webhook: `python -m scripts.set_telegram_webhook https://tu-url-publica`

**WhatsApp**
1. Crea una app en [developers.facebook.com](https://developers.facebook.com/) y agrega el producto WhatsApp.
2. Copia el token y el *Phone number ID* en el `.env`.
3. En *Configuración del webhook*, usa `https://tu-url-publica/webhook/whatsapp` y el mismo `WHATSAPP_VERIFY_TOKEN`. Suscríbete al campo `messages`.

## 🧪 Tests

```bash
pytest -q
```

Cubren el parseo de cada canal, la seguridad de los webhooks (token secreto y firma HMAC), el historial y su límite, los comandos, el panel con autenticación y el proveedor de IA (simulado con `httpx.MockTransport`, sin llamadas reales).

## 🧠 Decisiones técnicas

- **Fábrica `create_app()` con inyección de dependencias:** en los tests se reemplazan la IA y los canales por dobles de prueba, sin tocar el código de producción.
- **`BackgroundTasks` en los webhooks:** la IA puede tardar varios segundos y Telegram o Meta reintentan si no reciben respuesta rápido, lo que duplicaría mensajes.
- **Protocolos (`typing.Protocol`) para IA y canales:** cambiar de proveedor o agregar un canal no obliga a modificar la lógica central.
- **SQLite por defecto:** sin instalación. Para producción basta con cambiar `DATABASE_URL` a PostgreSQL.

## 🗺️ Mejoras futuras

- Respuestas con documentos propios del negocio (RAG).
- Derivación a un asesor humano desde el panel.
- Soporte para mensajes de voz (transcripción).

## 👤 Autor

**Bryan Sánchez Parra**, estudiante de Ingeniería de Software (Universidad de Guayaquil).
[LinkedIn](https://linkedin.com/in/bryan-sanchez-4045bb314) · [GitHub](https://github.com/Brysanchez12)

Licencia MIT.
