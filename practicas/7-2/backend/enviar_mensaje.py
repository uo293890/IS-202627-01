"""Prueba real de firebase-admin sin imprimir el token introducido."""
import getpass
import logging
from app import fcm

logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
fcm.inicializar()
if fcm.cred is None:
    raise SystemExit('Falta GOOGLE_APPLICATION_CREDENTIALS o app/serviceAccount.json')
token = getpass.getpass('Token FCM (entrada oculta): ').strip()
resultado = fcm.notificar_amigos([token], 'Prueba enviada desde Python')
print(resultado)
raise SystemExit(0 if resultado['correctos'] == 1 else 1)
