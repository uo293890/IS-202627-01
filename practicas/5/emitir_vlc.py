#!/usr/bin/env python3
"""Simula la camara del guion emitiendo un archivo desde VLC a Wowza por RTP/MPEG-TS."""
import argparse
import os
from pathlib import Path
import subprocess


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--servidor',required=True,help='IP de la VM Ubuntu')
    p.add_argument('--video',required=True,type=Path)
    p.add_argument('--vlc',default='vlc',help='Ejecutable VLC; en Windows puede ser una ruta completa')
    p.add_argument('--segundos',type=int,default=1800)
    p.add_argument('--log',type=Path)
    a=p.parse_args()
    if not a.video.is_file():p.error('No existe el archivo de video')
    salida='#transcode{vcodec=h264,vb=1100,fps=25,acodec=mp3,ab=128,channels=2,samplerate=44100}:rtp{dst='+a.servidor+',port=5004,mux=ts}'
    args=[a.vlc,'--intf=dummy','--no-one-instance','--no-qt-privacy-ask','--no-metadata-network-access',
          '--avcodec-hw=none','--no-video-title-show','--sout',salida,'--sout-keep',
          '--run-time='+str(a.segundos),'--play-and-exit']
    if a.log:args+=['--file-logging','--logfile='+str(a.log.resolve()),'--verbose=1']
    args.append(str(a.video.resolve()))
    print('VLC -> RTP/MPEG-TS -> '+a.servidor+':5004, H.264 + MP3',flush=True)
    proceso=subprocess.Popen(args,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
    print('PID VLC:',proceso.pid,flush=True)
    try:proceso.wait()
    except KeyboardInterrupt:
        proceso.terminate();proceso.wait()
    if proceso.returncode:raise SystemExit(proceso.returncode)


if __name__=='__main__':main()
