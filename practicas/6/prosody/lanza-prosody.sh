#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
docker network inspect pruebas >/dev/null
test -f etc/prosody/prosody.cfg.lua
mkdir -p data
docker run --rm -d --name prosody --network pruebas \
  -p 5222:5222 \
  -v "$(pwd)/etc/prosody:/etc/prosody" \
  -v "$(pwd)/data:/var/lib/prosody" \
  unclev/prosody-docker-extended:0.10

# La imagen descarga sus modulos al arrancar: el contenedor puede existir
# bastante antes de que el servicio acepte conexiones.
for ((intento=0; intento<90; intento++)); do
  if docker exec prosody bash -c '</dev/tcp/127.0.0.1/5222' 2>/dev/null; then
    echo 'Prosody preparado en el puerto 5222'
    exit 0
  fi
  if [ "$(docker inspect --format '{{.State.Running}}' prosody 2>/dev/null)" != true ]; then
    echo 'Prosody se ha detenido; consulta docker logs prosody' >&2
    exit 1
  fi
  sleep 2
done
echo 'Prosody aun no acepta conexiones; consulta docker logs prosody' >&2
exit 1
