#!/usr/bin/env python3
"""Pruebas reales de HTTP, manifiestos y segmentos; ejecutar en la VM."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import re
import subprocess
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

BASE=Path(__file__).resolve().parent
EV=BASE/'memoria/evidencias'
EV.mkdir(parents=True,exist_ok=True)
resultados={}

def pedir(url,headers=None):
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers or {}),timeout=30) as r:
        return r.status,dict(r.headers),r.read()

def probe(path):
    return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height,bit_rate','-show_entries','format=duration','-of','json',str(path)],text=True))

def bloque(nombre,valor):
    resultados[nombre]=valor
    print('\n'+nombre.upper()+'\n'+json.dumps(valor,ensure_ascii=False,indent=2),flush=True)
    if args.capturas:
        (EV/'.captura_lista').write_text(nombre)
        input('Captura preparada. Pulsa Intro para continuar: ')
        (EV/'.captura_lista').unlink(missing_ok=True)

def hls(nombre,ruta):
    url=stream+'/'+ruta+'/playlist.m3u8'
    status,headers,data=pedir(url)
    texto=data.decode();(EV/(nombre+'.m3u8')).write_text(texto)
    lineas=texto.splitlines();variantes=[]
    for i,linea in enumerate(lineas):
        if linea.startswith('#EXT-X-STREAM-INF'):
            variante=urllib.parse.urljoin(url,lineas[i+1]);s,h,b=pedir(variante)
            chunk=b.decode();(EV/(nombre+'_'+str(len(variantes))+'.m3u8')).write_text(chunk)
            segmento=next(x for x in chunk.splitlines() if x and not x.startswith('#'))
            uri=urllib.parse.urljoin(variante,segmento);s,h,b=pedir(uri)
            temporal=BASE/'.cache'/(nombre+'_'+str(len(variantes))+'.ts');temporal.parent.mkdir(exist_ok=True);temporal.write_bytes(b)
            metadatos=probe(temporal)
            assert s==200 and any(x['codec_type']=='video' for x in metadatos['streams'])
            variantes.append({'anuncio':linea,'segmento':uri,'http':s,'bytes':len(b),'multimedia':metadatos})
    assert len(variantes)==(4 if nombre=='abr' else 1), 'Numero de variantes inesperado'
    return {'http':status,'tipo':headers.get('Content-Type'),'variantes':variantes}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--servidor',default='127.0.0.1');p.add_argument('--capturas',action='store_true');p.add_argument('--sin-directo',action='store_true');args=p.parse_args()
    web='http://'+args.servidor;stream=web+':1935'
    bloque('entorno',{'fecha':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host':subprocess.check_output(['hostname'],text=True).strip(),'contenedores':subprocess.check_output(['docker','ps','--format','{{.Names}} | {{.Image}} | {{.Ports}}'],text=True).splitlines()})
    url=web+'/video5/big_buck_bunny.mp4';s,h,b=pedir(url,{'Range':'bytes=1048576-1049599'})
    original=(BASE/'html/video5/big_buck_bunny.mp4').read_bytes()[1048576:1049600]
    assert s==206 and b==original and len(b)==1024
    bloque('http_range',{'url':url,'estado':s,'Content-Range':h.get('Content-Range'),'Accept-Ranges':h.get('Accept-Ranges'),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'coincide_con_original':b==original})
    bloque('codecs_html5',{f.name:probe(f) for f in (BASE/'html/video5').glob('big_buck_bunny.*')})
    bloque('vod_hls',hls('vod','videodemanda/mp4:sample.mp4'))
    dash={}
    for nombre,ruta in [('vod','videodemanda/mp4:sample.mp4'),('abr','abr/smil:conejo.smil')]:
        s,h,b=pedir(stream+'/'+ruta+'/manifest.mpd');(EV/(nombre+'.mpd')).write_bytes(b)
        root=ET.fromstring(b)
        dash[nombre]={'http':s,'tipo':h.get('Content-Type'),'representaciones':[x.attrib for x in root.iter() if x.tag.endswith('Representation')]}
    bloque('mpeg_dash',dash)
    bloque('abr_hls',hls('abr','abr/smil:conejo.smil'))
    if not args.sin_directo:bloque('directo_hls',hls('directo','envivo/cam.stream'))
    bloque('configuracion',{'aplicaciones':{n:ET.parse(BASE/'wowza/conf'/n/'Application.xml').findtext('.//StreamType') for n in ('videodemanda','envivo','abr')},'smil':(BASE/'wowza/content/conejo.smil').read_text(),'entrada':(BASE/'wowza/content/cam.stream').read_text(),'arranque':(BASE/'wowza/conf/StartupStreams.xml').read_text()})
    (EV/'verificacion.json').write_text(json.dumps(resultados,ensure_ascii=False,indent=2)+'\n')
    print('\nVERIFICACION COMPLETADA')
