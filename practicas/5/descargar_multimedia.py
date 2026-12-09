#!/usr/bin/env python3
"""Descarga el material del guion, comprueba los ZIP y prepara los medios locales."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import urllib.request
import zipfile

BASE = Path(__file__).resolve().parent
ORIGEN = 'http://www.atc.uniovi.es/grado/4is/'
ARCHIVOS = {
    'VideosHTML5.zip': ('b1dc9f0b66d4f1a16b98e2afaf3a1d454ebbbb29f53b9dfbd5ddf358b0543935', 'html/video5'),
    'VideosABR.zip': ('94a2224927d6291cdb921f6927fe40241c0a81ee4dd61ef54f8c7e63aa2aa0e1', 'wowza/content'),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tv', action='store_true', help='descargar tambien el video para emitir en directo')
    args = parser.parse_args()
    cache = BASE / '.cache'; cache.mkdir(exist_ok=True)
    resultado = []
    for nombre, (esperado, carpeta) in ARCHIVOS.items():
        ruta = cache / nombre
        if not ruta.exists():
            urllib.request.urlretrieve(ORIGEN + nombre, ruta)
        digest = hashlib.sha256(ruta.read_bytes()).hexdigest()
        if digest != esperado:
            raise ValueError('El SHA256 del material ha cambiado: ' + nombre)
        destino = BASE / carpeta; destino.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(ruta) as z:
            for item in z.infolist():
                final = (destino / item.filename).resolve()
                if destino.resolve() not in final.parents:
                    raise ValueError('Ruta fuera del destino en el ZIP')
            z.extractall(destino)
        print(nombre, ruta.stat().st_size, digest, flush=True)
        resultado.append({'archivo': nombre, 'url': ORIGEN + nombre, 'bytes': ruta.stat().st_size, 'sha256': digest})
    shutil.copyfile(BASE/'html/video5/big_buck_bunny.mp4', BASE/'wowza/content/sample.mp4')
    if args.tv:
        ruta = cache / 'tv.mp4'
        if not ruta.exists():urllib.request.urlretrieve(ORIGEN+'tv.mp4', ruta)
        print('tv.mp4', ruta.stat().st_size, flush=True)
    ev = BASE/'memoria/evidencias'; ev.mkdir(parents=True, exist_ok=True)
    (ev/'descargas.json').write_text(json.dumps(resultado, indent=2), encoding='utf8')


if __name__ == '__main__':main()
