#!/usr/bin/env python3
"""Crea unicamente las tres cuentas locales de prueba y guarda sus claves fuera de Git."""
import json
import os
from pathlib import Path
import secrets
import subprocess

BASE=Path(__file__).resolve().parent
p=BASE/'.cache/usuarios.json'
if p.exists():raise SystemExit('Ya existe .cache/usuarios.json; no se modifican las cuentas')
p.parent.mkdir(exist_ok=True)
usuarios={n:secrets.token_urlsafe(20) for n in ('uo293890','companero','bot')}
for usuario,clave in usuarios.items():
    proceso=subprocess.run(['docker','exec','-i','prosody','prosodyctl','adduser',usuario+'@ingserv99'],
                           input=clave+'\n'+clave+'\n',text=True,capture_output=True)
    if proceso.returncode:raise SystemExit('Error creando '+usuario+': '+proceso.stderr)
    print('Creado '+usuario+'@ingserv99')
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:json.dump(usuarios,f,indent=2)
env=BASE/'.cache/bot.env'
fd=os.open(env,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:f.write('CLAVEBOT='+usuarios['bot']+'\n')
print('Claves locales guardadas en .cache/usuarios.json; no deben publicarse.')
