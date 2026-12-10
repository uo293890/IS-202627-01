#!/usr/bin/env python3
"""Segundo cliente LOCAL de laboratorio; no representa a otra persona."""
import asyncio
import json
from pathlib import Path
import ssl
from verificar_xmpp import Observador

BASE=Path(__file__).resolve().parent


async def main():
    claves=json.loads((BASE/'.cache/usuarios.json').read_text())
    c=Observador('companero@ingserv99/auxiliar',claves['companero'])
    c.ssl_context=ssl.create_default_context(cafile=str(BASE/'prosody/etc/prosody/certs/ingserv99.crt'))
    c.connect(('127.0.0.1',5222),force_starttls=True)
    await asyncio.wait_for(c.listo.wait(),15)
    c.send_presence(pstatus='Cliente auxiliar de la practica 6')
    print('Cliente auxiliar conectado',flush=True)
    try:
        while True:
            mensaje=await c.mensajes.get()
            if mensaje['type']!='chat':continue
            m=c.Message();m['to']=mensaje['from'];m['type']='chat';m['chat_state']='composing';m.send()
            await asyncio.sleep(.8)
            m=c.Message();m['to']=mensaje['from'];m['type']='chat';m['chat_state']='active'
            m['body']='Recibido en el cliente auxiliar: '+mensaje['body'];m.send()
    finally:c.disconnect()


if __name__=='__main__':asyncio.run(main())
