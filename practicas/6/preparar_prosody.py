#!/usr/bin/env python3
"""Prepara red, datos y certificado local sin guardar claves en el repositorio."""
from pathlib import Path
import shutil
import subprocess

BASE=Path(__file__).resolve().parent
IMAGEN='unclev/prosody-docker-extended:0.10'


def main():
    if subprocess.run(['docker','image','inspect',IMAGEN],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        subprocess.run(['docker','pull',IMAGEN],check=True)
    if subprocess.run(['docker','network','inspect','pruebas'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
        subprocess.run(['docker','network','create','pruebas'],check=True)
    etc=BASE/'prosody/etc/prosody';data=BASE/'prosody/data'
    data.mkdir(exist_ok=True,parents=True);certs=etc/'certs';certs.mkdir(exist_ok=True,parents=True)
    if not (etc/'prosody.cfg.lua').is_file():raise SystemExit('Falta la configuracion versionada de Prosody')
    crt=certs/'ingserv99.crt';key=certs/'ingserv99.key'
    if crt.exists()!=key.exists():raise SystemExit('El certificado y su clave deben existir juntos; no se sobrescriben')
    if not crt.exists():
        subprocess.run(['docker','run','--rm','-i','--name','is6_generar_certificado','--network','none',
            '-v',str(etc)+':/etc/prosody','-v',str(data)+':/var/lib/prosody',
            '--entrypoint','/usr/bin/prosodyctl',IMAGEN,'cert','generate','ingserv99'],input='\n'*12,text=True,check=True)
        for nombre in ('ingserv99.crt','ingserv99.key'):shutil.move(str(data/nombre),certs/nombre)
    print('Configuracion, datos y certificado preparados. Las claves quedan locales.')


if __name__=='__main__':main()
