"""Carga conversaciones de ejemplo para ver el panel con datos.

Uso:
    python -m scripts.seed_demo
"""
from datetime import timedelta

from app.config import get_settings
from app.database import build_session_factory
from app.models import Conversation, Message, utcnow

DEMO = [
    ("telegram", "51234001", "María Torres", [
        ("user", "Hola, ¿cuál es el horario de atención?"),
        ("assistant", "¡Hola María! Atendemos de lunes a viernes de 08:00 a 18:00 y los sábados de 09:00 a 13:00."),
        ("user", "¿Hacen envíos a Durán?"),
        ("assistant", "Sí, hacemos envíos a Durán. El costo depende del tamaño del pedido. ¿Quieres que te pase con un asesor para cotizarlo?"),
    ]),
    ("whatsapp", "593991234567", "Carlos Mendoza", [
        ("user", "Buenas tardes, quisiera saber el precio del mantenimiento de laptop"),
        ("assistant", "¡Buenas tardes, Carlos! El mantenimiento preventivo de laptop incluye limpieza interna y cambio de pasta térmica. ¿Me indicas la marca y el modelo para darte el valor exacto?"),
        ("user", "Es una Lenovo IdeaPad 3"),
        ("assistant", "Perfecto. Para la Lenovo IdeaPad 3 el mantenimiento toma alrededor de 2 horas. Un asesor te confirmará el precio por este chat en breve."),
    ]),
    ("telegram", "51234002", "Andrea Vera", [
        ("user", "¿Puedo pagar con transferencia?"),
        ("assistant", "Sí, aceptamos transferencias bancarias, tarjeta y efectivo en el local."),
    ]),
    ("whatsapp", "593987654321", "José Pincay", [
        ("user", "Necesito hablar con una persona"),
        ("assistant", "Claro, José. Te comunico con un asesor; te escribirá en breve por este mismo chat."),
    ]),
]


def main() -> None:
    factory = build_session_factory(get_settings().database_url)
    now = utcnow()
    with factory() as db:
        for i, (channel, user_id, name, msgs) in enumerate(DEMO):
            start = now - timedelta(hours=i * 3 + 1)
            conv = Conversation(channel=channel, user_id=user_id, user_name=name, created_at=start, updated_at=start)
            db.add(conv)
            db.flush()
            for j, (role, content) in enumerate(msgs):
                db.add(Message(conversation_id=conv.id, role=role, content=content,
                               created_at=start + timedelta(minutes=j)))
            conv.updated_at = start + timedelta(minutes=len(msgs))
        db.commit()
    print(f"Cargadas {len(DEMO)} conversaciones de ejemplo.")


if __name__ == "__main__":
    main()
