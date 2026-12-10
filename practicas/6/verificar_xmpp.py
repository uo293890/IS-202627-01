#!/usr/bin/env python3
"""Integra tres clientes reales con Prosody y registra solo stanzas sin autenticacion."""
import argparse
import asyncio
import datetime
import json
from pathlib import Path
import ssl
import sys
import xml.etree.ElementTree as ET
import slixmpp

BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'prosody/bot'))
from bot_sencillo import MyBot

EV=BASE/'memoria/evidencias'
traza=[]

def registrar(cliente,nombre):
    def filtro(sentido):
        def guardar(stanza):
            xml=getattr(stanza,'xml',None)
            if xml is not None and xml.tag.split('}')[-1] in ('iq','presence','message'):
                traza.append({'cliente':nombre,'sentido':sentido,'xml':ET.tostring(xml,encoding='unicode')})
            return stanza
        return guardar
    cliente.add_filter('in',filtro('recibida'))
    cliente.add_filter('out',filtro('enviada'))


class Observador(slixmpp.ClientXMPP):
    def __init__(self,jid,clave):
        super().__init__(jid,clave)
        self.listo=asyncio.Event();self.mensajes=asyncio.Queue();self.presencias=asyncio.Queue()
        self.register_plugin('xep_0030');self.register_plugin('xep_0085');self.register_plugin('xep_0071')
        self.add_event_handler('session_start',self.inicio)
        self.add_event_handler('message',self.mensaje)
        self.add_event_handler('changed_status',self.presencia)
    async def inicio(self,event):
        self.send_presence();await self.get_roster();self.listo.set()
    async def mensaje(self,event):
        if event['body']:await self.mensajes.put(event)
    async def presencia(self,event):await self.presencias.put(event)


async def recibir(cola,predicado,timeout=8):
    async def buscar():
        while True:
            evento=await cola.get()
            if predicado(evento):return evento
    return await asyncio.wait_for(buscar(),timeout)


async def probar(host):
    claves=json.loads((BASE/'.cache/usuarios.json').read_text())
    contexto=ssl.create_default_context(cafile=str(BASE/'prosody/etc/prosody/certs/ingserv99.crt'))
    a=Observador('uo293890@ingserv99/pruebas',claves['uo293890'])
    b=Observador('companero@ingserv99/pruebas',claves['companero'])
    bot=MyBot('bot@ingserv99/pruebas',claves['bot'],modo='inicial')
    listo_bot=asyncio.Event()
    async def listo(event):await bot.get_roster();listo_bot.set()
    bot.add_event_handler('session_start',listo)
    clientes=[a,b,bot];resultado={'fecha':datetime.datetime.now(datetime.timezone.utc).isoformat(),'slixmpp':slixmpp.__version__}
    try:
        for cliente,nombre in zip(clientes,['alumno','companero','bot']):
            registrar(cliente,nombre);cliente.ssl_context=contexto
            cliente.connect((host,5222),force_starttls=True)
        await asyncio.wait_for(asyncio.gather(a.listo.wait(),b.listo.wait(),listo_bot.wait()),20)
        resultado['tls']={str(c.boundjid):{'version':c.transport.get_extra_info('ssl_object').version(),'certificado_verificado':contexto.verify_mode==ssl.CERT_REQUIRED,'hostname_verificado':contexto.check_hostname} for c in clientes}
        await a.update_roster(b.boundjid.bare)
        await b.update_roster(a.boundjid.bare)
        a.send_presence(pto=b.boundjid.bare,ptype='subscribe')
        b.send_presence(pto=a.boundjid.bare,ptype='subscribed')
        b.send_presence(pto=a.boundjid.bare,ptype='subscribe')
        a.send_presence(pto=b.boundjid.bare,ptype='subscribed')
        for _ in range(30):
            ra=await a.get_roster();rb=await b.get_roster()
            sa=a.client_roster[b.boundjid.bare]['subscription'];sb=b.client_roster[a.boundjid.bare]['subscription']
            if sa==sb=='both':break
            await asyncio.sleep(.1)
        assert sa==sb=='both',(sa,sb)
        resultado['roster']={'alumno':sa,'companero':sb}
        estados=[]
        for etiqueta,show in [('Disponible',''),('Hablador','chat'),('Ausente','away'),('Ausencia extendida','xa'),('No molestar','dnd')]:
            estado='Estoy en clase de practicas' if show=='dnd' else ''
            a.send_presence(pshow=show,pstatus=estado)
            recibido=await recibir(b.presencias,lambda e:e['from'].bare==a.boundjid.bare and e['show']==show and e['status']==estado)
            estados.append({'estado':etiqueta,'show':recibido['show'],'status':recibido['status'],'xml':str(recibido)})
        resultado['presencia']=estados
        a.send_message(mto=b.boundjid.full,mbody='Hola, companero. Prueba real de XMPP.',mtype='chat')
        recibido=await recibir(b.mensajes,lambda e:e['body']=='Hola, companero. Prueba real de XMPP.')
        resultado['chat']={'cuerpo':recibido['body'],'origen':str(recibido['from']),'destino':str(recibido['to'])}
        for estado in ['active','composing','paused','inactive']:
            msg=a.Message();msg['to']=b.boundjid.full;msg['type']='chat';msg['chat_state']=estado;msg.send()
            await asyncio.sleep(.15)
        msg=a.Message();msg['to']=b.boundjid.full;msg['type']='chat'
        msg['body']='Mensaje en negrita y cursiva'
        msg['html']['body']='<p xmlns="http://www.w3.org/1999/xhtml">Mensaje en <strong>negrita</strong> y <em>cursiva</em></p>'
        msg.send();recibido=await recibir(b.mensajes,lambda e:e['body']=='Mensaje en negrita y cursiva')
        assert 'strong' in str(recibido) and 'em' in str(recibido)
        resultado['xhtml_im']={'body':recibido['body'],'xml':str(recibido)}
        a.send_message(mto=bot.boundjid.full,mbody='Mensaje del ejercicio inicial',mtype='chat')
        try:await recibir(a.mensajes,lambda e:e['from'].bare==bot.boundjid.bare,timeout=.6)
        except asyncio.TimeoutError:resultado['bot_inicial_sin_respuesta']=True
        else:raise AssertionError('El modo inicial no debe responder')
        bot.modo='eco';a.send_message(mto=bot.boundjid.full,mbody='Hola',mtype='chat')
        recibido=await recibir(a.mensajes,lambda e:e['from'].bare==bot.boundjid.bare)
        assert recibido['body']=='¿Hola?' and recibido['chat_state']=='active'
        resultado['eco']={'respuesta':recibido['body'],'destino':str(recibido['to']),'chatstate':recibido['chat_state']}
        bot.modo='calculadora';calculos=[]
        for expresion,esperado in [('=2**10','1024'),('=2+3*4','14'),('=1/0','Error:'),("=__import__('os').environ.get('CLAVEBOT')",'Error:'),('=2**1000000','Error:')]:
            a.send_message(mto=bot.boundjid.full,mbody=expresion,mtype='chat')
            recibido=await recibir(a.mensajes,lambda e:e['from'].bare==bot.boundjid.bare)
            assert recibido['body'].startswith(esperado),(expresion,recibido['body'])
            calculos.append({'entrada':expresion,'respuesta':recibido['body']})
        resultado['calculadora']=calculos
        for estado in ['active','composing','paused','inactive']:
            msg=a.Message();msg['to']=bot.boundjid.full;msg['type']='chat';msg['chat_state']=estado;msg.send()
            await asyncio.sleep(.15)
        a.send_message(mto=bot.boundjid.full,mbody='Un mensaje normal se ignora',mtype='normal')
        try:await recibir(a.mensajes,lambda e:e['from'].bare==bot.boundjid.bare,timeout=.6)
        except asyncio.TimeoutError:resultado['sin_eco_para_normal_o_chatstate_vacio']=True
        else:raise AssertionError('No debe responder a normal ni a chatstates vacios')
        recibidos=[x['xml'] for x in traza if x['cliente']=='companero' and x['sentido']=='recibida']
        for estado in ['active','composing','paused','inactive']:assert any(estado in x and 'chatstates' in x for x in recibidos)
        resultado['chatstates']=['active','composing','paused','inactive']
        resultado['resultado']='OK'
    finally:
        for cliente in clientes:cliente.disconnect()
        await asyncio.sleep(.2)
        EV.mkdir(exist_ok=True,parents=True)
        (EV/'stanzas.json').write_text(json.dumps(traza,ensure_ascii=False,indent=2)+'\n')
        (EV/'verificacion.json').write_text(json.dumps(resultado,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(resultado,ensure_ascii=False,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--servidor',default='127.0.0.1')
    asyncio.run(probar(p.parse_args().servidor))
