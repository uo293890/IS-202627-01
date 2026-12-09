#!/usr/bin/env python3
"""Decodifica ocho segundos por protocolo y guarda fotogramas reales de VLC."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--vlc',default='vlc');p.add_argument('--servidor',required=True)
p.add_argument('--salida',default='.cache/vlc')
args=p.parse_args();dest=Path(args.salida).resolve();dest.mkdir(parents=True,exist_ok=True)
base=args.servidor+':1935/videodemanda/mp4:sample.mp4'
urls={'hls':'http://'+base+'/playlist.m3u8','dash':'http://'+base+'/manifest.mpd','rtmp':'rtmp://'+base,'rtsp':'rtsp://'+base}
resultados=[]
for protocolo,url in urls.items():
    carpeta=dest/protocolo;carpeta.mkdir(exist_ok=True)
    # Una carpeta vacia impide confundir fotogramas viejos con esta ejecucion.
    if list(carpeta.glob('frame_*.png')):raise SystemExit('Usa otra carpeta de salida: ya contiene fotogramas')
    cmd=[args.vlc,'--intf=dummy','--no-qt-privacy-ask','--no-metadata-network-access','--no-one-instance','--avcodec-hw=none','--no-video-title-show','--vout=dummy','--aout=dummy','--video-filter=scene','--scene-path='+str(carpeta),'--scene-prefix=frame_','--scene-ratio=40','--run-time=8','--play-and-exit','--file-logging','--logfile='+str(carpeta/'vlc.log'),'--verbose=1']
    if protocolo=='rtsp':cmd+=['--rtsp-tcp']
    cmd.append(url)
    flags={'creationflags':subprocess.CREATE_NO_WINDOW} if sys.platform=='win32' else {}
    proceso=subprocess.Popen(cmd,**flags)
    try:codigo=proceso.wait(timeout=35)
    except subprocess.TimeoutExpired:proceso.terminate();codigo=proceso.wait(timeout=10)
    cantidad=len(list(carpeta.glob('frame_*.png')))
    fila={'protocolo':protocolo,'url':url,'exit':codigo,'fotogramas':cantidad}
    resultados.append(fila);print(fila,flush=True)
(dest/'resultados.json').write_text(json.dumps(resultados,indent=2))
if any(r['exit']!=0 or r['fotogramas']==0 for r in resultados):raise SystemExit(1)
