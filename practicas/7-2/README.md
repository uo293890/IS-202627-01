# Práctica 7.2: integración de servicios sobre móviles

[Memoria en preparación](memoria/memoria.md) · [PDF](memoria/memoria.pdf) ·
[Capturas reales](memoria/capturas) · [Evidencias](memoria/evidencias)

**Estado: desarrollo preparado; verificación completa pendiente.** El mapa se ha
ejecutado en el emulador. Pasan ocho pruebas Android y nueve del backend. Falta
completar las pruebas reales de GPS, HTTPS público/ngrok, MariaDB/Docker en Ubuntu
y notificaciones FCM. Firebase exige activar la verificación en dos pasos de la
cuenta de Google; no se ha creado un proyecto ni una clave de servicio.

## Estructura

- `amigos/`: proyecto Android independiente integrado mediante subtree, con su historial.
- `backend/`: copia del código de P2.2, ampliada para FCM sin alterar la práctica histórica.
- `compose.yaml`, `nginx.conf`: despliegue aislado MariaDB, Gunicorn y Nginx.
- `memoria/`: explicación de los veinte ejercicios, capturas y resultados comprobados.

## Ubuntu: primer despliegue

```bash
cd ~/repositorio_practicas/practicas/7-2
bash preparar-entorno.sh
docker compose ps
curl http://127.0.0.1:8072/api/amigos
```

El script genera contraseñas locales en `.env` con permisos restrictivos y usa el
volumen nuevo `is72_datos72`. El inicializador **rechaza bases con tablas**; no
borra datos y no debe repetirse al reiniciar. Para reinicios normales:

```bash
docker compose up -d
```

Solo Nginx publica un puerto, enlazado a `127.0.0.1:8072` de Ubuntu para usar un
túnel de pruebas sin publicar MariaDB o Gunicorn. No utiliza los contenedores ni
las bases de otras prácticas.

## Firebase y HTTPS

La configuración real aún está pendiente. Tras disponer del proyecto, colocar
la clave de servidor en `secrets/serviceAccount.json` (permisos 600); el contenedor
la lee desde un montaje de solo lectura, fuera de la imagen. Se excluye de Git
y de la construcción Docker. Re-crear el contenedor después de incorporarla:

```bash
docker compose up -d --force-recreate app
docker compose logs app
# Con ngrok instalado y vinculado a la cuenta del usuario:
ngrok http 8072
```

La URL HTTPS que anuncie ngrok se configura en el archivo privado
`amigos/amigos.properties`. El archivo cliente Firebase va en
`amigos/app/google-services.json`. Ninguno se sube a Git. La API sigue siendo el
ejemplo de laboratorio sin autenticación: usar únicamente datos ficticios en un
túnel temporal. Cerrarlo al terminar las comprobaciones.

Para comprobar el acceso privado al backend de Ubuntu desde el emulador de
Windows, también puede usarse un reenvío SSH de `127.0.0.1:8072` hacia
`127.0.0.1:8072` de Ubuntu, sin exponer el servicio a Internet.

## Pruebas y estado actual

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Las pruebas FCM usan un transporte simulado para comprobar los lotes y fallos;
no se presentan como mensajes recibidos desde Google. En Windows se ha probado
el backend con SQLite aislada y Flask en `127.0.0.1:8072`, además de editar una
posición real desde el navegador. Eso no sustituye la comprobación Docker/MariaDB.

Para terminar: desbloquear Firebase y Ubuntu, aceptar el permiso GPS del emulador,
configurar los dos JSON privados y ngrok, registrar el token, enviar la prueba de
consola y Python, comprobar web/API -> FCM -> nuevo GET y GPS -> PUT -> FCM.
Después se incorporarán las capturas restantes y se cerrará la memoria.
