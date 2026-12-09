#!/usr/bin/env python3
"""Extrae la configuracion local inicial sin sobrescribir las aplicaciones versionadas."""
from pathlib import Path
import subprocess
import shutil
import tempfile

BASE = Path(__file__).resolve().parent
IMAGEN = 'wowzamedia/wowza-streaming-engine-linux:4.8.17'


def main():
    destino=BASE/'wowza';destino.mkdir(exist_ok=True)
    if not (destino/'conf/Server.xml').exists():
        nombre='is5_config_inicial'
        subprocess.run(['docker','create','--name',nombre,'--entrypoint','/sbin/entrypoint.sh',IMAGEN],check=True)
        try:
            with tempfile.TemporaryDirectory(prefix='is5_conf_',dir=BASE) as temp:
                temp=Path(temp)
                for carpeta in ['conf','applications']:
                    subprocess.run(['docker','cp',nombre+':/usr/local/WowzaStreamingEngine/'+carpeta,str(temp/carpeta)],check=True)
                    shutil.copytree(temp/carpeta,destino/carpeta,dirs_exist_ok=True,
                                    ignore=lambda root,names:[n for n in names if (destino/Path(root).relative_to(temp)/n).exists()])
        finally:subprocess.run(['docker','rm',nombre],check=True)
    for nombre in ['vod','live','videodemanda','envivo','abr']:
        carpeta=destino/'applications'/nombre;carpeta.mkdir(parents=True,exist_ok=True)
        (carpeta/'.vacio').touch()
    (destino/'content').mkdir(exist_ok=True)
    for nombre,tipo in [('videodemanda','vod'),('envivo','live'),('abr','vod')]:
        d=destino/'conf'/nombre/'Application.xml'
        if not d.exists():
            d.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(destino/'conf'/tipo/'Application.xml',d)
    print('Configuracion local preparada. Las licencias y claves no se versionan.')


if __name__=='__main__':main()
