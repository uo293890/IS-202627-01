"""Comprueba HTTP real creando y borrando unicamente su propio amigo temporal.

No demuestra entrega FCM. No imprime tokens ni consulta /api/devices.
"""
import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
import requests

parser = argparse.ArgumentParser()
parser.add_argument('--base', default='http://127.0.0.1:8072')
parser.add_argument('--salida', type=Path, required=True)
parser.add_argument('--entorno', default='Backend HTTP; tipo de despliegue no comprobado por este script')
args = parser.parse_args()
session = requests.Session()
steps = []

def call(method, route, expected, **kwargs):
    response = session.request(method, args.base.rstrip('/') + route, timeout=10, **kwargs)
    steps.append({'metodo': method, 'ruta': route, 'estado': response.status_code})
    assert response.status_code == expected, (method, route, response.status_code)
    return response

name = 'Verifica72_' + uuid.uuid4().hex[:8]
friend_id = None
try:
    call('GET', '/api/amigos', 200)
    created = call('POST', '/api/amigos', 200, json={'name': name, 'lati': '43', 'longi': '-5'}).json()
    friend_id = created['id']
    assert call('GET', f'/api/amigo/byName/{name}', 200).json()['id'] == friend_id
    call('PUT', f'/api/amigo/{friend_id}', 200, json={'lati': '52.5200', 'longi': '13.4050'})
    current = call('GET', f'/api/amigo/{friend_id}', 200).json()
    assert (current['lati'], current['longi']) == ('52.5200', '13.4050')
    call('PUT', f'/api/amigo/{friend_id}', 422, json={'lati': 52.52})
    current = call('GET', f'/api/amigo/{friend_id}', 200).json()
    assert current['lati'] == '52.5200'
    call('GET', '/api/amigo/byName/NoExisteVerifica72', 404)
finally:
    if friend_id is not None:
        call('DELETE', f'/api/amigo/{friend_id}', 204)
result = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'resultado': 'OK',
          'alcance': args.entorno + '; esta prueba HTTP no acredita entrega FCM',
          'pasos': steps, 'limpieza': 'Solo se borro el amigo temporal creado por esta prueba'}
args.salida.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
print(f'OK: {len(steps)} intercambios HTTP; solo datos propios de prueba')
