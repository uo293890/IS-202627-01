#!/usr/bin/env python3
"""Prueba dos cuentas propias en proveedores XMPP distintos, con TLS verificado."""
import asyncio
import datetime
import json
from pathlib import Path
import ssl
import uuid
from verificar_xmpp import Observador, recibir, registrar, traza

BASE = Path(__file__).resolve().parent
EV = BASE / 'memoria/evidencias'


async def probar():
    cuentas = json.loads((BASE / '.cache/cuentas_publicas.json').read_text())
    dominios = ['xmpp.jp', 'jabber.hot-chilli.net']
    servidores = ['gw.xmpp.jp', 'jabber.hot-chilli.net']
    clientes = [Observador(cuentas[d]['jid'] + '/verificacion', cuentas[d]['clave']) for d in dominios]
    resultado = {'fecha': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 'cuentas_propias': True, 'servidores': servidores}
    try:
        for cliente, dominio, servidor in zip(clientes, dominios, servidores):
            cliente.ssl_context = ssl.create_default_context()
            registrar(cliente, dominio)
            cliente.add_event_handler('presence_subscribe',
                lambda e, c=cliente: c.send_presence(pto=e['from'].bare, ptype='subscribed'))
            cliente.connect((servidor, 5222), force_starttls=True)
            cliente.default_domain = cliente.boundjid.domain
        await asyncio.wait_for(asyncio.gather(*(c.listo.wait() for c in clientes)), 45)
        resultado['tls'] = {str(c.boundjid): {
            'version': c.transport.get_extra_info('ssl_object').version(),
            'certificado_verificado': c.ssl_context.verify_mode == ssl.CERT_REQUIRED,
            'hostname_verificado': c.ssl_context.check_hostname,
        } for c in clientes}
        a, b = clientes
        await a.update_roster(b.boundjid.bare, name='Cuenta propia Hot-Chilli')
        await b.update_roster(a.boundjid.bare, name='Cuenta propia XMPP.JP')
        for origen, destino in [(a, b), (b, a)]:
            origen.send_presence(pto=destino.boundjid.bare, ptype='subscribe')
        for _ in range(45):
            await asyncio.sleep(1)
            await asyncio.gather(a.get_roster(), b.get_roster())
            sa = a.client_roster[b.boundjid.bare]['subscription']
            sb = b.client_roster[a.boundjid.bare]['subscription']
            if sa == sb == 'both':
                break
        assert sa == sb == 'both', (sa, sb)
        resultado['roster'] = {a.boundjid.bare: sa, b.boundjid.bare: sb}
        token = uuid.uuid4().hex[:8]
        intercambios = []
        for origen, destino, texto in [(a, b, 'Hola desde XMPP.JP'), (b, a, 'Respuesta desde Hot-Chilli')]:
            cuerpo = f'{texto}. Prueba P6 {token}.'
            origen.send_message(mto=destino.boundjid.bare, mbody=cuerpo, mtype='chat')
            recibido = await recibir(destino.mensajes,
                lambda e: e['body'] == cuerpo and e['from'].bare == origen.boundjid.bare, timeout=30)
            intercambios.append({'origen': str(recibido['from']), 'destino': str(recibido['to']),
                                  'cuerpo': recibido['body'], 'xml': str(recibido)})
        resultado['intercambios'] = intercambios
        resultado['resultado'] = 'OK'
    except Exception as error:
        resultado['resultado'] = 'ERROR'
        resultado['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        for cliente in clientes:
            cliente.disconnect()
        await asyncio.sleep(.2)
        EV.mkdir(parents=True, exist_ok=True)
        (EV / 'federacion.json').write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + '\n')
        (EV / 'federacion_stanzas.json').write_text(json.dumps(traza, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    asyncio.run(probar())
