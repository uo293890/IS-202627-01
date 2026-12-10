#!/usr/bin/env python3
"""Bot de los ejercicios 6-9, completado a partir de la plantilla del guion."""
import argparse
import getpass
import logging
import os
from pathlib import Path
import ssl
import slixmpp
from calculadora import calcular


class MyBot(slixmpp.ClientXMPP):
    def __init__(self,jid,password,modo='calculadora'):
        super().__init__(jid,password)
        self.modo=modo
        self.add_event_handler('session_start',self.callback_para_session_start)
        self.add_event_handler('message',self.callback_para_message)
        self.register_plugin('xep_0030')
        self.register_plugin('xep_0085')
        estados={'active':'esta activo','composing':'esta escribiendo...',
                 'paused':'ha parado de escribir','inactive':'esta inactivo','gone':'ha salido del chat'}
        for estado,texto in estados.items():
            async def callback(event,texto=texto):
                print(f'{event["from"].bare} {texto}',flush=True)
            self.add_event_handler('chatstate_'+estado,callback)

    async def callback_para_session_start(self,event):
        self.send_presence()
        await self.get_roster()
        print(f'Sesion iniciada: {self.boundjid}; roster recibido; modo {self.modo}',flush=True)

    async def callback_para_message(self,event):
        cuerpo=event['body']
        if event['type']!='chat' or not cuerpo or event['from'].bare==self.boundjid.bare:
            return
        print(f'Recibido de {event["from"]}: {cuerpo}',flush=True)
        if self.modo=='inicial':return
        respuesta=f'¿{cuerpo}?'
        if self.modo=='calculadora' and cuerpo.startswith('='):
            try:respuesta=str(calcular(cuerpo[1:]))
            except ValueError as e:respuesta='Error: '+str(e)
        msg=self.Message()
        msg['to']=event['from']  # Full JID: responde al mismo recurso.
        msg['type']='chat'
        msg['body']=respuesta
        msg['chat_state']='active'
        msg.send()
        print(f'Respuesta a {event["from"]}: {respuesta}',flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--jid',default=os.getenv('BOT_JID','bot@ingserv99'))
    p.add_argument('--servidor',default=os.getenv('XMPP_HOST','127.0.0.1'))
    p.add_argument('--puerto',type=int,default=5222)
    p.add_argument('--certificado',type=Path,default=Path(os.getenv('XMPP_CA',str(Path(__file__).resolve().parents[1]/'etc/prosody/certs/ingserv99.crt'))))
    p.add_argument('--modo',choices=['inicial','eco','calculadora'],default=os.getenv('BOT_MODO','calculadora'))
    args=p.parse_args()
    clave=os.getenv('CLAVEBOT') or getpass.getpass('Clave del bot: ')
    if not args.certificado.is_file():p.error('falta el certificado de confianza; prepara primero Prosody')
    contexto=ssl.create_default_context(cafile=str(args.certificado))
    cliente=MyBot(args.jid,clave,args.modo)
    cliente.ssl_context=contexto
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    cliente.connect((args.servidor,args.puerto),force_starttls=True)
    # La identidad XMPP es el dominio del JID, aunque el transporte use IP/DNS Docker.
    cliente.default_domain=cliente.boundjid.domain
    try:cliente.process(forever=True)
    except KeyboardInterrupt:
        cliente.disconnect()


if __name__=='__main__':main()
