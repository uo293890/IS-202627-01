# Práctica 7.2: integración de servicios sobre móviles

[Memoria en preparación](memoria/memoria.md) · [PDF](memoria/memoria.pdf) ·
[Capturas reales](memoria/capturas) · [Evidencias](memoria/evidencias)

**Estado: verificación completa pendiente.** Ya funcionan mapa, amigos, polling,
identidad y giro, GPS simulado y el backend Docker/MariaDB de Ubuntu. El proyecto
Firebase está creado y se ha registrado un token FCM real. Pasan ocho pruebas
Android y nueve del backend. Faltan HTTPS/ngrok y la prueba real de los avisos FCM;
la clave privada del servidor espera autorización y ngrok espera inicio de sesión.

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

El proyecto y la configuración Android ya funcionan. Falta autorizar la clave
del servidor y configurar HTTPS. Colocar la clave autorizada en
`secrets/serviceAccount.json` (permisos 600); el contenedor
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

Las pruebas unitarias FCM usan un transporte simulado para comprobar lotes y
fallos; no se presentan como mensajes recibidos desde Google. Además se ha probado
el backend real en Docker/MariaDB, con Nginx y Gunicorn. El puerto local 8072 de
Windows se reenvía por SSH a Ubuntu. Las primeras pruebas SQLite se conservan
identificadas como tales. Los tokens reales se ocultan en las evidencias.

Para terminar: autorizar y montar la clave privada del servidor, iniciar sesión
en ngrok y configurar HTTPS; enviar las pruebas de consola y Python y comprobar
web/API -> FCM -> nuevo GET y GPS -> PUT -> FCM sin polling.
Después se incorporarán las capturas restantes y se cerrará la memoria.
