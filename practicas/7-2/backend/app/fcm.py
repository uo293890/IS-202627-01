"""Notificaciones tras el commit. Las credenciales se montan fuera de la imagen."""
import logging
import os
from pathlib import Path
import firebase_admin
from firebase_admin import credentials, messaging

log = logging.getLogger(__name__)
cred = None
firebase_app = None


def inicializar():
    global cred, firebase_app
    if firebase_app is not None:
        return
    ruta = Path(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS",
                str(Path(__file__).with_name("serviceAccount.json"))))
    if not ruta.is_file():
        log.warning("FCM sin credenciales: HTTP disponible; envios desactivados")
        return
    try:
        cred = credentials.Certificate(str(ruta))
        # Nombre propio: permite pruebas y no interfiere con otros usos del SDK.
        firebase_app = firebase_admin.initialize_app(cred, name="amigos")
        log.info("FCM inicializado")
    except Exception as exc:
        cred = None
        firebase_app = None
        log.error("No se pudo inicializar FCM (%s)", type(exc).__name__)


def notificar_amigos(tokens, body):
    """Deduplica y divide en lotes de 500; no imprime tokens ni claves.

    Las notificaciones del guion se procesan con la app en primer plano.
    El resultado distingue omision, envio y fallos; una averia FCM nunca
    revierte una escritura ya confirmada en MariaDB.
    """
    destinos = list(dict.fromkeys(t for t in tokens if isinstance(t, str) and t.strip()))
    if not destinos or cred is None or firebase_app is None:
        log.info("FCM omitido: %s", "sin dispositivos" if not destinos else "sin credenciales")
        return {"estado": "omitido", "correctos": 0, "fallidos": 0}
    correctos = fallidos = 0
    for comienzo in range(0, len(destinos), 500):
        lote = destinos[comienzo:comienzo + 500]
        mensaje = messaging.MulticastMessage(
            notification=messaging.Notification(title="Amigos", body=body),
            data={"event": "friends_changed"},
            tokens=lote,
        )
        try:
            resultado = messaging.send_each_for_multicast(mensaje, app=firebase_app)
            correctos += resultado.success_count
            fallidos += resultado.failure_count
        except Exception as exc:
            fallidos += len(lote)
            log.error("Error de envio FCM (%s)", type(exc).__name__)
    log.info("FCM: correctos=%d fallidos=%d; evento=%s", correctos, fallidos, body)
    return {"estado": "enviado", "correctos": correctos, "fallidos": fallidos}
